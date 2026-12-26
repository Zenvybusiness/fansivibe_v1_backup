"""KE4.1 offline Excel-to-FFO ingestion utility (dry-run by default).

Reads a KE2 Master workbook produced per docs/validation/knowledge_expansion/ke2,
validates it against the KE2 field dictionary and KE4.0 mapping resolution,
and produces draft *proposals* plus a structured report. It never writes to
the authoritative corpus, never assigns canonical identities to real records,
and never creates review/publication state. ``--stage`` (via the CLI wrapper)
writes proposals to an isolated staging directory outside the corpus tree.

Workbook contents are treated as untrusted input: formulas are rejected,
archive parts are allowlisted, sizes are bounded, and workbook-controlled
values never become filesystem paths or governance state.
"""

from __future__ import annotations

import collections
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from app.data.ffo import SCHEMA_DIR, corpus as ffo_corpus, staging_governance as governance

ROOT = Path(__file__).resolve().parents[4]
KE2_DIR = ROOT / 'docs' / 'validation' / 'knowledge_expansion' / 'ke2'
KE4_DIR = ROOT / 'docs' / 'validation' / 'knowledge_expansion' / 'ke4'
DICTIONARY_CSV = KE2_DIR / 'KE2_field_dictionary.csv'
MAPPING_CSV = KE4_DIR / 'KE4_0_field_mapping_resolution.csv'
VOCAB_CSV = KE2_DIR / 'KE2_controlled_vocabularies.csv'

MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_EXPANSION_RATIO = 20
MAX_SHEETS = 64
MAX_ROWS = 50_000
MAX_COLS = 512
ALLOWED_PART = re.compile(
    r'^(\[Content_Types\]\.xml|_rels/\.rels|docProps/(core|app)\.xml|'
    r'xl/(workbook\.xml|sharedStrings\.xml|styles\.xml|calcChain\.xml|theme/theme1\.xml|_rels/workbook\.xml\.rels|worksheets/sheet\d+\.xml))$'
)
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
REL_NS = 'http://schemas.openxmlformats.org/package/2006/relationships'

DOMAIN_SHEETS = ['01_Face', '02_Hairstyles', '03_Beard_Grooming', '04_Colors_Palettes',
                 '05_Garments', '06_Footwear', '07_Accessories', '08_Outfits',
                 '09_Aesthetics', '10_Occasions_Lifestyle', '11_Trends',
                 '12_Principles', '13_Rules', '14_Relationships', '15_Evidence',
                 '16_Visuals', '17_Review']
IGNORED_SHEETS = {'README', 'VOCAB', 'EXAMPLES'}
UNKNOWN = '\x00UNKNOWN\x00'
LIST_FIELDS = {'aliases', 'evidence_refs', 'related_records', 'visual_ref_ids',
               'member_color_refs', 'member_roles', 'required_components',
               'optional_components', 'compatibility_conditions', 'substitutions',
               'adaptations', 'characteristic_colors', 'characteristic_materials',
               'characteristic_garments', 'cultural_refs', 'climate_season_refs',
               'materials', 'linked_claims', 'texture_compat', 'density_compat',
               'face_relationships', 'required_inputs', 'exceptions_non_equivalence',
               'applies_to_refs', 'principle_refs'}
ENUM_FIELDS = {'operation': 'operation', 'record_type': 'record_type', 'domain': 'domain',
               'collection_status': 'collection_status', 'validation_status': 'validation_status',
               'review_status': 'review_status', 'permission_internal': 'permission',
               'permission_commercial': 'permission', 'permission_publication': 'permission',
               'permission_training': 'permission', 'reference_type': 'visual_type',
               'provenance_type': 'visual_type', 'record_class': None,
               'claim_role': 'claim_role', 'review_outcome': 'review_outcome',
               'styling_effort': 'effort', 'accessory_category': 'accessory_category'}
SYNTHETIC_ID = re.compile(r'^(synthetic|test)-', re.I)
SAFE_NAME = re.compile(r'[^A-Za-z0-9._-]')


class IngestError(Exception):
    """Batch-level fatal problem (rejected workbook)."""


def canonical_digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def doc_digest(doc: dict) -> str:
    return canonical_digest(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode('utf-8'))


def build_base_manifest(docs: list[dict]) -> dict:
    """Content-bound base snapshot for update batches (KE4.2 Task B)."""
    records = {d['doc_id']: {'version': d.get('version'), 'digest': doc_digest(d)}
               for d in docs if d.get('doc_id')}
    body = {'format': 'ke4.2-base-binding/1',
            'corpus_full_digest': ffo_corpus.content_digest(docs),
            'records': records}
    body['manifest_digest'] = canonical_digest(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode('utf-8'))
    return body


def load_base_manifest(path: Path) -> dict:
    manifest = json.loads(Path(path).read_text(encoding='utf-8'))
    body = {k: v for k, v in manifest.items() if k != 'manifest_digest'}
    expect = canonical_digest(json.dumps(body, sort_keys=True, ensure_ascii=False).encode('utf-8'))
    if manifest.get('manifest_digest') != expect:
        raise IngestError('base manifest digest mismatch (binding tampered or stale format)')
    if manifest.get('format') != 'ke4.2-base-binding/1':
        raise IngestError(f"unsupported base manifest format: {manifest.get('format')}")
    return manifest


def _excel_serial_to_iso(value: str) -> str:
    try:
        from datetime import timedelta
        days = int(float(value))
        return (datetime(1899, 12, 30) + timedelta(days=days)).date().isoformat()
    except Exception:
        return value


# ---------------------------------------------------------------- reader

def _col_index(ref: str) -> int:
    letters = re.match(r'([A-Z]+)', ref or '')
    n = 0
    for ch in (letters.group(1) if letters else ''):
        n = n * 26 + (ord(ch) - 64)
    return n


def read_workbook(path: Path) -> dict:
    """Return {'sheets': {name: {'headers': [...], 'rows': [(row_no, {field: raw})]}},
    'sha256': str, 'sheet_order': [...]}. Raises IngestError on any contract breach."""
    data = path.read_bytes()
    if len(data) > MAX_FILE_BYTES:
        raise IngestError(f'workbook exceeds {MAX_FILE_BYTES} bytes')
    digest = canonical_digest(data)
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise IngestError(f'malformed zip archive: {exc}') from exc
    names = zf.namelist()
    if len(names) != len(set(names)):
        raise IngestError('duplicate members in workbook archive')
    total_uncompressed = sum(zf.getinfo(n).file_size for n in names)
    if total_uncompressed > max(len(data) * MAX_EXPANSION_RATIO, len(data) + 1024 * 1024):
        raise IngestError('archive expansion ratio exceeds bound (possible zip bomb)')
    for n in names:
        if n.endswith('/'):
            continue
        if not ALLOWED_PART.match(n):
            raise IngestError(f'unsupported workbook part: {n}')
    def _xml(part: str) -> ET.Element:
        try:
            return ET.fromstring(zf.read(part))
        except ET.ParseError as exc:
            raise IngestError(f'malformed XML in {part}: {exc}') from exc
    wb_root = _xml('xl/workbook.xml')
    rels_root = _xml('xl/_rels/workbook.xml.rels')
    rel_targets = {}
    for rel in rels_root.findall(f'{{{REL_NS}}}Relationship'):
        target = rel.get('Target') or ''
        if 'external' in (rel.get('TargetMode') or '').lower():
            raise IngestError('external workbook relationships are not allowed')
        rel_targets[rel.get('Id')] = target
    sheet_names = []
    for sh in wb_root.iter(f'{{{NS["m"]}}}sheet'):
        rid = sh.get(f'{{{NS["r"]}}}id')
        target = rel_targets.get(rid or '', '')
        if not target or '..' in target or target.startswith('/'):
            raise IngestError(f'invalid relationship target for sheet {sh.get("name")}')
        sheet_names.append((sh.get('name') or '', 'xl/' + target if not target.startswith('xl/') else target))
    if len(sheet_names) > MAX_SHEETS:
        raise IngestError('too many worksheets')
    shared_strings: list[str] = []
    if 'xl/sharedStrings.xml' in names:
        ss_root = _xml('xl/sharedStrings.xml')
        for si in ss_root.findall('m:si', NS):
            shared_strings.append(''.join(t.text or '' for t in si.iter(f'{{{NS["m"]}}}t')))
    sheets: dict[str, dict] = {}
    total_rows = 0
    for sheet_name, part in sheet_names:
        if part not in names:
            raise IngestError(f'missing worksheet part {part}')
        root = _xml(part)
        rows: dict[int, dict[int, str]] = defaultdict(dict)
        max_row = 0
        for row_el in root.iter(f'{{{NS["m"]}}}row'):
            r_no = int(row_el.get('r') or (max_row + 1))
            max_row = max(max_row, r_no)
            for cell in row_el.findall('m:c', NS):
                if cell.find('m:f', NS) is not None:
                    raise IngestError(f'formula cells are not allowed (sheet {sheet_name}, row {r_no})')
                ref = cell.get('r') or ''
                col = _col_index(ref)
                if col == 0 or col > MAX_COLS:
                    raise IngestError(f'column bound exceeded in sheet {sheet_name}')
                ctype = cell.get('t') or 'n'
                v_el = cell.find('m:v', NS)
                is_el = cell.find('m:is', NS)
                if ctype == 'inlineStr' and is_el is not None:
                    val = ''.join(t.text or '' for t in is_el.iter(f'{{{NS["m"]}}}t'))
                elif v_el is None or v_el.text is None:
                    val = ''
                elif ctype == 's':
                    idx = int(float(v_el.text))
                    val = shared_strings[idx] if 0 <= idx < len(shared_strings) else ''
                elif ctype == 'b':
                    val = 'true' if v_el.text == '1' else 'false'
                else:
                    val = v_el.text
                rows[r_no][col] = val
        total_rows += len(rows)
        if total_rows > MAX_ROWS:
            raise IngestError('row bound exceeded')
        headers: list[str] = []
        data_rows: list[tuple[int, dict[str, str]]] = []
        if rows:
            first = min(rows)
            max_col = max((max(cells) for cells in rows.values()), default=0)
            headers = [rows[first].get(c, '').strip() for c in range(1, max_col + 1)]
            for r_no in sorted(rows):
                if r_no == first:
                    continue
                rec = {}
                for ci, h in enumerate(headers, 1):
                    if h:
                        rec[h] = rows[r_no].get(ci, '')
                data_rows.append((r_no, rec))
        sheets[sheet_name] = {'headers': headers, 'rows': data_rows}
    return {'sheets': sheets, 'sha256': digest, 'sheet_order': [n for n, _ in sheet_names]}


# ---------------------------------------------------------------- contract

def _load_csv(path: Path) -> list[dict]:
    if not path.exists():
        raise IngestError(f'required register not found: {path}')
    with path.open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def load_contract() -> dict:
    dictionary = _load_csv(DICTIONARY_CSV)
    mapping = _load_csv(MAPPING_CSV)
    vocab_rows = _load_csv(VOCAB_CSV)
    by_sheet: dict[str, list[str]] = defaultdict(list)
    shared: list[str] = []
    required: dict[tuple[str, str], str] = {}
    for r in dictionary:
        if r['sheet'] == '(shared)':
            shared.append(r['field_name'])
        else:
            by_sheet[r['sheet']].append(r['field_name'])
        required[(r['sheet'], r['field_name'])] = r.get('required_status', '')
    field_class: dict[tuple[str, str], str] = {}
    for r in mapping:
        field_class[(r['sheet'], r['field_name'])] = r.get('resolution_class', '')
    vocabs: dict[str, set[str]] = defaultdict(set)
    for r in vocab_rows:
        if r['status'].startswith('existing') and '(' not in r['value'] and '…' not in r['value']:
            for token in r['value'].split('/'):
                token = token.strip()
                if token:
                    vocabs[r['vocabulary']].add(token)
    return {'shared': shared, 'by_sheet': dict(by_sheet), 'required': required,
            'field_class': field_class, 'vocabs': dict(vocabs)}


def check_contract(wb: dict, contract: dict) -> list[str]:
    errors: list[str] = []
    sheets = wb['sheets']
    for name in DOMAIN_SHEETS:
        if name not in sheets:
            errors.append(f'missing required worksheet: {name}')
            continue
        expected = contract['shared'] + contract['by_sheet'].get(name, [])
        got = sheets[name]['headers']
        if len(got) != len(set(got)):
            errors.append(f'{name}: duplicate headers')
        if got != expected:
            errors.append(f'{name}: header contract mismatch (workbook {len(got)} cols vs dictionary {len(expected)})')
    return errors


# ---------------------------------------------------------------- records

def _is_unknown(v: str) -> bool:
    return bool(v) and v.strip().upper() == 'UNKNOWN'


def _is_na(v: str) -> bool:
    return bool(v) and v.strip().upper() in ('N/A', 'NA')


def extract_records(wb: dict, *, require_complete_rows: bool = False) -> list[dict]:
    records = []
    for sheet in DOMAIN_SHEETS:
        data = wb['sheets'].get(sheet)
        if not data:
            continue
        for row_no, rec in data['rows']:
            if all(not (v or '').strip() for v in rec.values()):
                continue
            if not require_complete_rows and not (rec.get('collection_record_id') or '').strip():
                continue  # blank template row: no proposal
            records.append({'sheet': sheet, 'row': row_no, 'fields': rec})
    return records


def normalize_record(rec: dict, contract: dict) -> tuple[dict, list[str]]:
    """Return (normalized fields, row errors). Blank→None, UNKNOWN→marker, N-A→None+flag."""
    errors: list[str] = []
    out: dict = {}
    vocabs = contract['vocabs']
    for field, raw in rec['fields'].items():
        val = (raw or '').strip()
        if val == '':
            out[field] = None
            continue
        if _is_unknown(val):
            out[field] = UNKNOWN
            continue
        if _is_na(val):
            out[field] = None
            out[f'{field}__na'] = True
            continue
        if field in LIST_FIELDS:
            parts = [p.strip() for p in val.replace('\\;', '\x00').split(';')]
            out[field] = [p.replace('\x00', ';') for p in parts if p != '']
            continue
        vocab_name = ENUM_FIELDS.get(field)
        if vocab_name and vocab_name in vocabs and vocabs[vocab_name]:
            if val not in vocabs[vocab_name]:
                errors.append(f"{field}: value '{val}' not in controlled vocabulary {vocab_name}")
        if field == 'review_date' and re.fullmatch(r'\d+(\.\d+)?', val):
            out[field] = _excel_serial_to_iso(val)
            continue
        if field == 'existing_version':
            try:
                out[field] = int(val)
            except ValueError:
                errors.append('existing_version: not an integer')
                out[field] = None
            continue
        out[field] = val
    return out, errors


def _populated(fields: dict, names) -> dict:
    return {k: fields[k] for k in names if fields.get(k) is not None and fields.get(k) != UNKNOWN}


# ---------------------------------------------------------------- transforms

DIRECT_PAYLOAD = {
    '05_Garments': [('category', 'category'), ('fit', 'fit'), ('silhouette', 'silhouette'),
                   ('sleeves', 'sleeve'), ('length', 'length'), ('pattern_ref', 'pattern')],
    '06_Footwear': [('formality', 'formality'), ('comfort_practical', 'comfort')],
    '07_Accessories': [('formality', 'formality')],
    '04_Colors_Palettes': [('display_name', 'name'), ('color_family', 'semantic_family')],
    '02_Hairstyles': [('display_name', 'name')],
    '03_Beard_Grooming': [('display_name', 'name')],
    '09_Aesthetics': [('display_name', 'name')],
}


class CorpusIndex:
    def __init__(self, docs):
        self.docs = docs
        self.by_doc_id = {d['doc_id']: d for d in docs if d.get('doc_id')}
        self.by_canonical = {d['canonical_id']: d for d in docs
                             if d.get('doc_type') == 'term' and d.get('canonical_id')}
        self.aliases: dict[str, str] = {}
        for d in docs:
            if d.get('doc_type') == 'alias':
                self.aliases[(d.get('alias') or '').lower()] = d.get('canonical_id')
                if d.get('canonical_id'):
                    self.aliases[d['canonical_id']] = d['canonical_id']

    def find(self, ref: str):
        if ref in self.by_canonical:
            return 'term', self.by_canonical[ref]
        if ref in self.by_doc_id:
            return self.by_doc_id[ref].get('doc_type', ''), self.by_doc_id[ref]
        return None, None


def _class_of(contract, sheet, field):
    cls = contract['field_class'].get((sheet, field)) or contract['field_class'].get(('(shared)', field)) or ''
    return cls[:1]


def _unsupported(contract, sheet, fields):
    """Populated class-5/6 domain fields → (field, class) list."""
    out = []
    for f, v in fields.items():
        if v is None or v == UNKNOWN or f.endswith('__na'):
            continue
        if _class_of(contract, sheet, f) in ('5', '6'):
            out.append((f, _class_of(contract, sheet, f)))
    return out


def _set_profile(payload: dict, key: str, value) -> None:
    profile = payload.setdefault('profile', {})
    if not isinstance(profile, dict):
        payload['profile'] = {'_prior': profile}
        profile = payload['profile']
    profile[key] = value


def transform_termsheet(sheet, fields, base_doc, index=None):
    """Term payload patch for supported fields. Returns (doc, notes)."""
    doc = deepcopy(base_doc)
    payload = doc.setdefault('payload', {})
    notes = []
    for src, dst in DIRECT_PAYLOAD.get(sheet, []):
        if fields.get(src) is not None and fields.get(src) != UNKNOWN:
            payload[dst] = fields[src]
    if sheet == '08_Outfits':
        for src in ('required_components', 'optional_components', 'compatibility_conditions',
                    'layering', 'substitutions', 'adaptations'):
            val = fields.get(src)
            if not val or val == UNKNOWN:
                continue
            items = val if isinstance(val, list) else [val]
            if src.endswith('_components'):
                resolved = []
                for ref in items:
                    _, target = index.find(str(ref)) if index is not None else (None, None)
                    resolved.append((target.get('canonical_id') or str(ref)) if target else str(ref))
                payload[src] = resolved
                if any((index is None or index.find(str(ref))[1] is None) for ref in items):
                    notes.append(f'{src}: unresolved component reference retained as label')
            else:
                payload[src] = items
    if sheet == '05_Garments':
        if fields.get('neckline_collar'):
            payload['neckline'] = fields['neckline_collar']
            notes.append('neckline_collar→payload.neckline (collar split pending RG-06)')
        if fields.get('material_ref'):
            refs = fields['material_ref'] if isinstance(fields['material_ref'], list) else fields['material_ref'].split(';')
            payload['material'] = [ref.strip() for ref in refs if ref.strip()]
        if fields.get('construction'):
            payload['construction_notes'] = fields['construction']
    if sheet == '06_Footwear':
        if fields.get('category'):
            payload['subcategory'] = fields['category']
        if fields.get('materials'):
            payload['material'] = ', '.join(fields['materials']) if isinstance(fields['materials'], list) else fields['materials']
        if fields.get('sole_heel'):
            payload['sole_type'] = fields['sole_heel']
    if sheet == '07_Accessories':
        if fields.get('category'):
            payload['subcategory'] = fields['category']
        if fields.get('materials'):
            payload['material'] = ', '.join(fields['materials']) if isinstance(fields['materials'], list) else fields['materials']
        if fields.get('scale') and doc.get('entity_kind') == 'bag':
            payload['size'] = fields['scale'] if not isinstance(fields['scale'], list) else ', '.join(fields['scale'])
    if sheet == '01_Face':
        if fields.get('characteristic_description'):
            payload['characteristic_description'] = fields['characteristic_description']
    if sheet == '02_Hairstyles':
        if fields.get('construction'):
            payload['construction_notes'] = fields['construction']
        # hair.schema: texture/volume/length are payload-root strings; profile is closed
        def _known(v):
            values = v if isinstance(v, list) else [v]
            return any(x for x in values
                       if x and x != UNKNOWN and not str(x).upper().startswith('UNKNOWN'))
        for src, dst in (('texture_compat', 'texture'), ('volume_distribution', 'volume'),
                         ('current_length_req', 'length')):
            v = fields.get(src)
            if _known(v):
                payload[dst] = ', '.join(v) if isinstance(v, list) else v
            elif v is not None:
                notes.append(f'{src} is UNKNOWN/unsupported: not written to payload (explicit unknown preserved in sidecar)')
        for src in ('density_compat', 'target_length', 'hairline_notes'):
            if fields.get(src):
                notes.append(f'{src} retained staging-sidecar only (no schema path — RG-06)')
        if fields.get('variant_of'):
            payload['variant_of'] = fields['variant_of']
    if sheet == '03_Beard_Grooming':
        if fields.get('construction'):
            payload['construction_notes'] = fields['construction']
        for src in ('density_growth', 'length'):
            if fields.get(src):
                notes.append(f'{src} retained staging-sidecar only (profile closed — RG-06)')
        if fields.get('variant_of'):
            payload['variant_of'] = fields['variant_of']
    if sheet == '09_Aesthetics':
        if fields.get('substyle_of'):
            payload['variant_of'] = fields['substyle_of']
    if sheet == '10_Occasions_Lifestyle':
        if fields.get('dress_requirements'):
            payload['possible_dress_requirements'] = fields['dress_requirements']
        if fields.get('practical_conditions'):
            payload['practical_requirements'] = fields['practical_conditions']
    return doc, notes


def _new_doc(doc_type, entity_kind, proposed_id, fields):
    return {'doc_id': proposed_id, 'doc_type': doc_type, 'entity_kind': entity_kind,
            'status': 'draft', 'version': 1, 'language': 'en',
            'provenance': {'source': 'KE4.1 staged proposal', 'source_type': 'INFERRED', 'confidence': None},
            'payload': {}}


# Primary entity kind per domain (used for creates). Updates may target any
# kind the domain legitimately owns, e.g. a construction term in KE9A.
DOMAIN_KINDS = {
    'KE5': ('grooming', 'face'), 'KE6': ('hair',), 'KE7': ('grooming',), 'KE8': ('color',),
    'KE9A': ('garment', 'garment_construction'), 'KE9B': ('footwear',),
    'KE9C': ('accessory', 'bag', 'jewelry'), 'KE10': ('outfit',),
    'KE11': ('aesthetic',), 'KE12': ('occasion',), 'KE13': ('trend',),
}
DOMAIN_KIND = {domain: kinds[0] for domain, kinds in DOMAIN_KINDS.items()}
DOMAIN_TERM_SHEET = {
    'KE5': '03_Beard_Grooming', 'KE6': '02_Hairstyles', 'KE7': '03_Beard_Grooming',
    'KE8': '04_Colors_Palettes', 'KE9A': '05_Garments', 'KE9B': '06_Footwear',
    'KE9C': '07_Accessories', 'KE10': '08_Outfits', 'KE11': '09_Aesthetics',
    'KE12': '10_Occasions_Lifestyle', 'KE13': '11_Trends',
}


def _relationship_domains(index, target):
    kinds = set()
    for key in ('subject', 'object'):
        dtype, endpoint = index.find(target.get(key))
        if dtype == 'term' and endpoint:
            kinds.add(endpoint.get('entity_kind'))
    return {domain for domain, allowed in DOMAIN_KINDS.items() if kinds & set(allowed)}


def plan_record(rec, fields, index: CorpusIndex, contract, batch_proposed, base_manifest=None, *, allocation=None):
    """Return outcome dict for one record (proposal doc may be None)."""
    sheet = rec['sheet']
    outcome = {'sheet': sheet, 'row': rec['row'],
               'collection_record_id': fields.get('collection_record_id'),
               'operation': fields.get('operation'), 'outcome': 'hold',
               'canonical_id': None, 'doc_id': None, 'proposal': None,
               'sidecar': {}, 'unsupported': [], 'errors': [], 'warnings': []}
    sidecar_keys = ('collection_record_id', 'operation', 'collection_status', 'validation_status',
                    'review_status', 'notes_unresolved', 'record_class')
    outcome['sidecar'] = {k: fields[k] for k in sidecar_keys if fields.get(k) is not None}
    for f in ('review_status', 'review_outcome', 'lifecycle_action_requested'):
        if fields.get(f):
            outcome['warnings'].append(f'{f}: authority-claiming workbook value ignored (AD-7)')
    unsupported = _unsupported(contract, sheet, fields)
    outcome['unsupported'] = [{'field': f, 'class': c} for f, c in unsupported]
    operation = fields.get('operation')
    if operation not in ('create', 'update'):
        outcome['errors'].append('operation must be create or update')
        outcome['outcome'] = 'reject'
        return outcome
    # face sheet: all domain content held (RG-01)
    existing_ref = fields.get('existing_canonical_id')
    proposed_id = fields.get('proposed_new_identity')
    kind = allocation.scope.entity_kind if allocation else (
        'face' if sheet == '01_Face' else DOMAIN_KIND.get(fields.get('domain') or '', '')
    )

    def _finish(doc, canonical_id=None):
        if isinstance(doc, dict) and doc.get('status') in ('published', 'reviewed'):
            doc['status'] = 'draft'
            outcome['warnings'].append('published/reviewed target: proposal staged as draft-only, never in place')
        outcome['doc_id'] = doc.get('doc_id') if isinstance(doc, dict) else None
        outcome['canonical_id'] = canonical_id
        outcome['proposal'] = doc
        if unsupported:
            outcome['outcome'] = 'hold'
            outcome['errors'].append(f"unsupported populated fields held: {[u['field'] for u in outcome['unsupported']]}")
        else:
            outcome['outcome'] = 'update' if operation == 'update' else 'create'
        return outcome

    if operation == 'update':
        if not existing_ref:
            outcome['errors'].append('update requires existing_canonical_id')
            return outcome
        dtype, base = index.find(existing_ref)
        if base is None:
            outcome['errors'].append(f'update target not found: {existing_ref}')
            return outcome
        outcome['canonical_id'] = base.get('canonical_id') or existing_ref
        version = fields.get('existing_version')
        if version is None:
            outcome['errors'].append('update requires existing_version binding (no silent substitution)')
            return outcome
        if version != base.get('version'):
            outcome['errors'].append(f'stale version: workbook {version} != corpus {base.get("version")}')
            outcome['outcome'] = 'conflict'
            return outcome
        if base_manifest is None:
            outcome['errors'].append('base-content binding required for updates: supply --base-manifest prepared against the collection snapshot')
            return outcome
        entry = (base_manifest.get('records') or {}).get(base.get('doc_id'))
        if entry is None:
            outcome['errors'].append(f'base binding missing target: {base.get("doc_id")}')
            return outcome
        if entry.get('digest') != doc_digest(base):
            outcome['errors'].append('base-digest-mismatch: corpus content changed since binding was prepared')
            return outcome
        if entry.get('version') != version:
            outcome['errors'].append(f'workbook version {version} != binding version {entry.get("version")}')
            outcome['outcome'] = 'conflict'
            return outcome
        outcome['warnings'].append('version+base-digest verified against prepared binding manifest')
        if sheet in ('13_Rules', '12_Principles'):
            doc = deepcopy(base); payload = doc.setdefault('payload', {})
            when = payload.setdefault('when', {})
            for src, dst in (('when_styling_variable', 'styling_variable'), ('when_visible_zone', 'visible_zone'), ('when_comparison', 'comparison')):
                if fields.get(src):
                    when[dst] = fields[src]
            if fields.get('effect_finding'):
                payload['effect'] = fields['effect_finding']
            if fields.get('exceptions_non_equivalence'):
                cur = payload.setdefault('non_equivalence_invariants', [])
                for item in fields['exceptions_non_equivalence']:
                    if item not in cur:
                        cur.append(item)
            return _finish(doc, outcome['canonical_id'])
        if sheet == '14_Relationships':
            doc = deepcopy(base)
            for src in ('subject_ref', 'object_ref', 'rel_type'):
                if fields.get(src):
                    doc[src.replace('_ref', '')] = fields[src]
            return _finish(doc, outcome['canonical_id'])
        if sheet == '08_Outfits' or (sheet == '04_Colors_Palettes' and fields.get('record_class') == 'palette'):
            outcome['errors'].append('palette/formula rows must target via create-grouping; use operation=create with the templates rule as grouping target (see planner)')
            return outcome
        doc, notes = transform_termsheet(sheet, fields, base, index)
        outcome['warnings'].extend(notes)
        return _finish(doc, outcome['canonical_id'])

    # create
    if not proposed_id:
        outcome['errors'].append('create requires proposed_new_identity')
        return outcome
    if allocation is not None:
        proposed_id = allocation.scope.doc_id
    if allocation is None and not SYNTHETIC_ID.match(proposed_id or ''):
        outcome['errors'].append('create held: canonical identity assignment requires governance approval (non-synthetic identity)')
        return outcome
    if proposed_id in batch_proposed:
        outcome['errors'].append(f'duplicate proposed identity in batch: {proposed_id}')
        outcome['outcome'] = 'conflict'
        return outcome
    batch_proposed.add(proposed_id)
    aliases = fields.get('aliases') or []
    for a in aliases:
        if isinstance(a, str) and a.lower() in index.aliases:
            outcome['errors'].append(f'alias collision: {a}')
            outcome['outcome'] = 'conflict'
            return outcome
    if sheet in ('13_Rules', '12_Principles'):
        doc = _new_doc('rule', kind, proposed_id, fields)
        when = {}
        for src, dst in (('when_styling_variable', 'styling_variable'), ('when_visible_zone', 'visible_zone'), ('when_comparison', 'comparison')):
            if fields.get(src):
                when[dst] = fields[src]
        doc['payload'] = {'when': when, 'effect': fields.get('principle_statement') or fields.get('effect_finding') or ''}
        return _finish(doc)
    if sheet == '14_Relationships':
        doc = _new_doc('relationship', kind, proposed_id, fields)
        doc.update({'subject': fields.get('subject_ref'), 'object': fields.get('object_ref'),
                    'rel_type': fields.get('rel_type')})
        return _finish(doc)
    effective_class = fields.get('record_class') or (allocation.scope.record_class if allocation else None)
    if ((sheet == '08_Outfits' and effective_class != 'term')
            or (sheet == '04_Colors_Palettes' and effective_class == 'palette')):
        outcome['errors'].append('palette/formula creates are grouped by planner into rule-payload proposals')
        outcome['outcome'] = 'hold'
        return outcome
    doc = _new_doc('term', kind, proposed_id, fields)
    doc['canonical_id'] = allocation.canonical_id if allocation else proposed_id
    doc, notes = transform_termsheet(sheet, fields, doc, index)
    outcome['warnings'].extend(notes)
    if fields.get('display_name'):
        doc.setdefault('payload', {})['name'] = fields['display_name']
    if allocation and kind in ('grooming', 'garment', 'accessory'):
        default_key = 'style' if kind == 'grooming' else 'subcategory'
        doc['payload'].setdefault(default_key, allocation.name)
    if allocation and kind == 'hair':
        payload = doc['payload']
        payload['style'] = allocation.name
        payload['profile'] = json.loads(allocation.hair_profile_json)
        if allocation.parent:
            canonical_id, revision = allocation.parent
            payload['catalog_classification'] = 'named_variation'
            payload['variant_of'] = {'canonical_id': canonical_id, 'revision': revision}
    return _finish(doc, doc['canonical_id'] if allocation else None)


def _group_payload_records(records, outcomes, index: CorpusIndex):
    """Merge palette (04) and formula (08) creates into rule-payload update proposals."""
    groups: dict[str, list] = defaultdict(list)
    for rec, out in zip(records, outcomes):
        fields = rec['_fields']
        if rec['sheet'] == '04_Colors_Palettes' and fields.get('operation') == 'create' and fields.get('record_class') == 'palette':
            groups['palette'].append((rec, out))
        elif (rec['sheet'] == '08_Outfits' and fields.get('operation') == 'create'
              and fields.get('record_class') != 'term'):
            groups['formula'].append((rec, out))
    for kind, items in groups.items():
        target_id = 'rule-color-palette-vocabulary' if kind == 'palette' else 'rule-k11-outfit-templates'
        _, base = index.find(target_id)
        if base is None:
            for _, out in items:
                out['errors'].append(f'grouping target missing: {target_id}')
            continue
        proposal = deepcopy(base)
        payload = proposal.setdefault('payload', {})
        merged_outcome = None
        for rec, out in items:
            fields = rec['_fields']
            wanted = fields.get('proposed_new_identity')
            if not wanted or not SYNTHETIC_ID.match(wanted):
                out['errors'].append('identity approval required for new payload entry (non-synthetic identity)')
                out['outcome'] = 'hold'
                continue
            if kind == 'palette':
                members = fields.get('member_color_refs') or []
                bad = [m for m in members if index.find(m)[1] is None]
                if bad:
                    out['errors'].append(f'unresolved palette member colors: {bad}')
                    out['outcome'] = 'hold'
                    continue
                entry = {'label': fields.get('display_name') or wanted, 'definition': fields.get('description') or '',
                         'requires': members, 'limitations': [fields['notes_unresolved']] if fields.get('notes_unresolved') else []}
                payload.setdefault('palettes', {})[wanted] = entry
            else:
                entry = {'formula_id': wanted, 'name': fields.get('display_name') or wanted,
                         'intended_purpose': fields.get('description') or '', 'roles': []}
                for comp in fields.get('required_components') or []:
                    entry['roles'].append({'role': comp, 'required': True, 'minimum': 1, 'maximum': None, 'alternatives': [], 'conditions': []})
                for comp in fields.get('optional_components') or []:
                    entry['roles'].append({'role': comp, 'required': False, 'minimum': 0, 'maximum': None, 'alternatives': [], 'conditions': []})
                if fields.get('compatibility_conditions'):
                    entry['conditions'] = fields['compatibility_conditions']
                existing_ids = {f.get('formula_id') for f in payload.get('formulas') or []}
                if wanted in existing_ids:
                    out['errors'].append(f'duplicate formula_id already in templates rule: {wanted}')
                    out['outcome'] = 'conflict'
                    continue
                payload.setdefault('formulas', []).append(entry)
            out['proposal'] = None
            out['doc_id'] = target_id
            out['outcome'] = 'update'
            out['warnings'].append(f'grouped into {target_id} payload proposal')
            merged_outcome = proposal
        if merged_outcome is not None:
            # attach merged proposal to first grouped outcome
            first = next(o for _, o in items if o['outcome'] == 'update')
            first['proposal'] = merged_outcome
            first['outcome'] = 'update'
    return outcomes


def validate_snapshot(snapshot_docs: list[dict]) -> dict[str, list[str]]:
    """Cross-document checks over a candidate snapshot (corpus + proposals)."""
    errors: dict[str, list[str]] = defaultdict(list)
    canon: dict[str, str] = {}
    for d in snapshot_docs:
        if d.get('doc_type') != 'term':
            continue  # alias docs legitimately repeat their target's canonical_id
        cid = d.get('canonical_id')
        if cid:
            if cid in canon:
                errors[d['doc_id']].append(f'duplicate canonical_id in snapshot: {cid}')
            canon.setdefault(cid, d['doc_id'])
    known_objects = set(canon) | {'modernism', 'hip-hop'}
    for d in snapshot_docs:
        if d.get('doc_type') == 'relationship':
            for end in ('subject', 'object'):
                v = d.get(end)
                if v and not str(v).startswith('EXTERNAL:') and v not in known_objects:
                    errors[d['doc_id']].append(f'relationship {end} target not in snapshot: {v}')
    return {k: v for k, v in errors.items() if v}


def apply_claims_csv(outcomes: list[dict], claims_rows: list[dict], registry: dict, *,
                     fixture_only: bool = False) -> list[dict]:
    """Attach explicitly-proposed draft claims to batch proposals (KE4.2 Task C).

    Claim IDs are deterministic provisional 'draft-<ref>' identities; rows
    marked disposition=hold are reported, never attached. Evidence must
    resolve in the batch registry. Returns per-claim outcome records.
    """
    results: list[dict] = []
    by_doc: dict[str, dict] = {}
    for out in outcomes:
        if out.get('proposal') is not None and out['proposal'].get('doc_id'):
            by_doc[out['proposal']['doc_id']] = out
    for row in claims_rows:
        ref = (row.get('collection_claim_ref') or '').strip()
        target = (row.get('target_doc_id') or '').strip()
        rec = {'collection_claim_ref': ref, 'target_doc_id': target, 'outcome': 'hold', 'draft_claim_id': None}
        disposition = (row.get('disposition') or 'attach').strip().lower()
        if disposition != 'attach':
            if fixture_only:
                rec['outcome'] = 'omitted' if disposition == 'hold' else 'reject'
                rec['reason'] = 'explicit optional hold' if disposition == 'hold' else 'invalid claim disposition'
            else:
                rec['reason'] = f"disposition={row.get('disposition')} (held by design)"
            results.append(rec)
            continue
        if fixture_only and (not ref or not target or None in row or None in row.values()):
            rec['reason'] = 'claim requires an exact reference, target and CSV shape'
            results.append(rec)
            continue
        out = by_doc.get(target)
        if out is None:
            rec['reason'] = 'claim target not in batch proposals'
            results.append(rec)
            continue
        claim_id = 'draft-' + ref.lower()
        proposal = out['proposal']
        existing_ids = {c.get('claim_id') for c in (proposal.get('claims') or [])}
        if claim_id in existing_ids:
            rec['reason'] = f'duplicate draft claim id: {claim_id}'
            rec['outcome'] = 'conflict'
            results.append(rec)
            continue
        support = (row.get('support') or 'limited').strip()
        if support not in ('supported', 'limited', 'unknown'):
            rec['reason'] = f'invalid support value: {support}'
            results.append(rec)
            continue
        evidence = []
        missing = []
        for ev_id in [e.strip() for e in (row.get('evidence_ids') or '').split(';') if e.strip()]:
            reg = registry.get(ev_id)
            if reg is None:
                missing.append(ev_id)
                continue
            loc = reg.get('locator') or ''
            section = reg.get('accessed_section') or ''
            evidence.append({'kind': 'external', 'reference': loc, 'locator': section}
                            if str(loc).startswith('http') else {'kind': 'local', 'doc_id': loc})
        if missing:
            rec['reason'] = f'evidence refs not in registry: {missing}'
            results.append(rec)
            continue
        claim = {'claim_id': claim_id, 'claim_type': (row.get('claim_type') or '').strip(),
                 'statement': (row.get('statement') or '').strip(), 'evidence': evidence,
                 'support': support,
                 'applicability': {'scope': (row.get('conditions') or '').strip()},
                 'limitations': [row['limitations'].strip()] if row.get('limitations') else [],
                 'uncertainty': (row.get('uncertainty') or '').strip()}
        proposal.setdefault('claims', []).append(claim)
        rec['outcome'] = 'attached'
        rec['draft_claim_id'] = claim_id
        rec['reason'] = 'provisional draft claim (identity pending governance; not authoritative)'
        results.append(rec)
    return results


def _fixture_contract_inputs():
    paths = [MAPPING_CSV, DICTIONARY_CSV, VOCAB_CSV,
             ffo_corpus.knowledge_path(ffo_corpus._RELATIONSHIPS_PATH, 'relationships/relationship_types.json'),
             ffo_corpus.knowledge_path(ffo_corpus._ALIASES_PATH, 'aliases/canonical_aliases.json'),
             *sorted(SCHEMA_DIR.glob('*.schema.json'))]
    return {path.name: canonical_digest(path.read_bytes()) for path in paths}


def _fixture_operation(grant, rec, fields, allocations, index, selected):
    domain = fields.get('domain')
    sheet = rec['sheet']
    operation = fields.get('operation')
    record_class = fields.get('record_class') or ''
    if not record_class:
        record_class = fields.get('record_type') or ''
    if sheet == '14_Relationships' and fields.get('conditions') not in (None, UNKNOWN):
        raise governance.GovernanceError('relationship conditions require a scoped evidence claim')
    if operation == 'create':
        allocation = allocations.get((domain, sheet, fields.get('proposed_new_identity')))
        if (allocation is None or allocation.scope.record_class != record_class
                or allocation.scope.doc_type != fields.get('record_type')):
            raise governance.GovernanceError('create requires a matching fixture allocation')
        if sheet == '04_Colors_Palettes' and record_class != 'color':
            raise governance.GovernanceError('grouped palette creation is outside fixture scope')
        if allocation.scope.doc_type == 'term' and (
            fields.get('display_name') != allocation.name
            or set(fields.get('aliases') or ()) != set(allocation.aliases)
            or fields.get('existing_canonical_id') or fields.get('variant_of')
        ):
            raise governance.GovernanceError('workbook identity differs from the allocation')
        if sheet == '02_Hairstyles' and not (
            fields.get('construction') and fields['construction'] != UNKNOWN
        ):
            raise governance.GovernanceError('hairstyle construction is required')
        return allocation
    dtype, target = index.find(fields.get('existing_canonical_id'))
    if operation != 'update' or target is None:
        raise governance.GovernanceError('update requires an exact existing target and grant')
    if dtype == 'relationship' and target.get('entity_kind') is None:
        kind = DOMAIN_KIND.get(domain, '')
        domain_ok = domain in _relationship_domains(index, target)
    else:
        kind = target['entity_kind']
        domain_ok = kind in DOMAIN_KINDS.get(domain, ())
    expected_sheet = DOMAIN_TERM_SHEET.get(domain)
    if (not domain_ok or (
        (dtype == 'term' and sheet != expected_sheet)
        or (dtype == 'relationship' and sheet != '14_Relationships')
        or (dtype == 'rule' and sheet not in ('12_Principles', '13_Rules'))
        or dtype not in ('term', 'relationship', 'rule')
        or fields.get('record_type') != ('principle' if sheet == '12_Principles' else dtype)
    ) or fields.get('aliases') or fields.get('variant_of') or fields.get('proposed_new_identity')):
        raise governance.GovernanceError('update representation or identity edit is outside fixture scope')
    scope = governance.Scope(domain, sheet, record_class, operation, dtype, kind, target['doc_id'])
    if scope not in grant.scopes or target['doc_id'] in selected:
        raise governance.GovernanceError('update scope missing or selected predecessor requires supersession')
    if fields.get('display_name') and fields['display_name'] != target['payload'].get('name'):
        raise governance.GovernanceError('existing identity rename requires separate reconciliation')
    return None


def _fixture_validate(outcomes, report, snapshot):
    errors = []
    attached = defaultdict(set)
    for result in report.get('claims', ()):
        if result['outcome'] == 'attached':
            attached[result['target_doc_id']].add(result['draft_claim_id'])
        elif result['outcome'] != 'omitted':
            errors.append(f"claim {result['collection_claim_ref']} failed: {result['reason']}")
    canonical_ids = {doc['canonical_id'] for doc in snapshot.values() if doc['doc_type'] == 'term'}

    def evidence_valid(ref):
        if ref['kind'] == 'local':
            return ref['doc_id'] in snapshot
        try:
            url = urlsplit(ref['reference'])
            return url.scheme in ('https', 'http') and url.hostname and ref['locator']
        except ValueError:
            return False

    for outcome in outcomes:
        doc = outcome.get('proposal')
        if not doc or outcome['outcome'] not in ('create', 'update'):
            if outcome['outcome'] == 'noop' and outcome['sheet'] == '15_Evidence' and outcome['errors']:
                errors.extend(outcome['errors'])
            continue
        if doc['status'] != 'draft':
            errors.append(f"{doc['doc_id']}: fixture proposals must be drafts")
        if doc['doc_type'] == 'relationship' and not {doc['subject'], doc['object']} <= canonical_ids:
            errors.append(f"{doc['doc_id']}: relationship requires two exact canonical endpoints")
        claims = [c for c in doc.get('claims', ()) if c['claim_id'] in attached[doc['doc_id']]]
        for claim in claims:
            if not claim['evidence'] or not all(evidence_valid(ref) for ref in claim['evidence']):
                errors.append(f"{doc['doc_id']}: attached claim requires resolved evidence and locators")
        if outcome['outcome'] == 'create' and not any(
            claim['support'] in ('supported', 'limited') and claim['statement']
            and claim['applicability']['scope'] and any(claim['limitations'])
            and claim['evidence'] and all(evidence_valid(ref) for ref in claim['evidence'])
            for claim in claims
        ):
            errors.append(f"{doc['doc_id']}: essential scoped evidence-linked claim missing")
    if not errors and all(o['outcome'] in ('create', 'update', 'noop') for o in outcomes):
        try:
            ffo_corpus.build_index(list(snapshot.values()))
        except (ValueError, KeyError, TypeError) as exc:
            errors.append(f'fixture overlay: {exc}')
    return errors


def _stage_fixture(authority, base_digest, report, outcomes, commit):
    if (report['governance_errors']
            or any(o['outcome'] not in ('create', 'update', 'noop') for o in outcomes)
            or not any(o.get('proposal') for o in outcomes)):
        return {'path': None, 'status': 'not-staged-blocking-outcomes-present'}
    files = {}
    filenames = set()
    sidecar = []
    for outcome in outcomes:
        if outcome.get('proposal'):
            doc_id = outcome['doc_id']
            if SAFE_NAME.search(doc_id) or doc_id in ('.', '..') or doc_id.casefold() in filenames:
                raise IngestError('unsafe or conflicting fixture record filename')
            filenames.add(doc_id.casefold())
            files[f'records/{doc_id}.json'] = governance.encode(outcome['proposal'])
        if outcome['sidecar']:
            sidecar.append({key: outcome[key] for key in ('sheet', 'row', 'collection_record_id', 'sidecar')})
    files['sidecar.json'] = governance.encode(sidecar)
    files['report.json'] = governance.encode({key: value for key, value in report.items()
                                             if key not in ('staged', 'workbook')})
    try:
        return commit(authority, base_digest, report['batch_id'], files)
    except (governance.GovernanceError, OSError) as exc:
        report['governance_errors'].append(str(exc))
        return {'path': None, 'status': 'not-staged-fixture-integrity-failure'}


def run_import(workbook_path: Path, stage_dir: Path | None = None, base_manifest: dict | None = None,
               claims_csv: Path | None = None, *,
               fixture_authority: governance.FixtureAuthority | None = None,
               _fixture_commit=governance.commit_fixture) -> dict:
    if fixture_authority is not None and type(fixture_authority) not in (
        governance.FixtureAuthority, governance.OperationalUpdateAuthority, governance.DevelopmentKnowledgeAuthority
    ):
        raise IngestError('invalid fixture authority injection')
    if type(fixture_authority) is governance.OperationalUpdateAuthority and _fixture_commit is governance.commit_fixture:
        raise IngestError('operational planning requires the broker callback')
    contract_inputs = _fixture_contract_inputs() if fixture_authority else None
    wb = read_workbook(workbook_path)
    contract = load_contract()
    contract_errors = check_contract(wb, contract)
    docs = ffo_corpus.load_documents()
    index = CorpusIndex(docs)
    binding_key = (base_manifest or {}).get('manifest_digest', 'unbound')
    batch_seed = wb['sha256'] + canonical_digest(
        json.dumps({'mapping': str(MAPPING_CSV), 'base_full': ffo_corpus.content_digest(docs),
                    'binding': binding_key}, sort_keys=True).encode())
    report = {'batch_id': batch_seed[:16], 'workbook_sha256': wb['sha256'],
              'mapping_sha256': canonical_digest(MAPPING_CSV.read_bytes()) if MAPPING_CSV.exists() else None,
              'base_binding': {'manifest_digest': binding_key if base_manifest else None,
                               'corpus_full_digest': (base_manifest or {}).get('corpus_full_digest')},
              'workbook': str(workbook_path), 'contract_errors': contract_errors,
              'base_corpus': {'documents': len(docs),
                              'published_digest': ffo_corpus.content_digest([d for d in docs if d.get('status') == 'published']),
                              'full_digest': ffo_corpus.content_digest(docs)},
              'records': [], 'staged': None}
    if contract_errors:
        report['records'] = []
        report['summary'] = {'fatal': 'workbook contract violated; no records processed'}
        return report
    if fixture_authority:
        try:
            if base_manifest != build_base_manifest(docs):
                raise governance.GovernanceError('current full base manifest required')
            if stage_dir is not None and Path(stage_dir).absolute() != fixture_authority.output_root:
                raise governance.GovernanceError('requested output is not the trusted fixture root')
            allocations, effective, selected = governance.prepare(fixture_authority, docs, binding_key)
        except (ValueError, TypeError, KeyError, OSError) as exc:
            report['governance_errors'] = [str(exc)]
            report['summary'] = {'fatal': 'fixture authorization or identity reconciliation failed'}
            return report
        claims_data = Path(claims_csv).read_bytes() if claims_csv is not None else None
        report['plan'] = {
            'format': ('gg3-o2-update-plan/1' if type(fixture_authority) is governance.OperationalUpdateAuthority
                       else 'gg3-dev-knowledge-plan/1' if type(fixture_authority) is governance.DevelopmentKnowledgeAuthority
                       else 'gg3.2-fixture-plan/1'),
            'workbook': wb['sha256'],
            'claims': canonical_digest(claims_data) if claims_data is not None else None,
            'contract': contract_inputs, 'base_binding': binding_key,
            'authority': fixture_authority.fingerprint(),
        }
        grant = fixture_authority.grant
        report['authorization'] = {
            'decision_ref': grant.decision_ref, 'registry_id': grant.registry_id,
            'registry_revision': grant.registry_revision, 'grant_id': grant.grant_id,
            'grant_revision': grant.grant_revision, 'authority': grant.authority,
            'operator': grant.operator, 'revocation_ref': grant.revocation_ref,
        }
        report['batch_id'] = canonical_digest(governance.encode(report['plan']))
    raw_records = extract_records(wb, require_complete_rows=bool(fixture_authority))
    seen_ids: set[str] = set()
    batch_proposed: set[str] = set()
    outcomes: list[dict] = []
    for rec in raw_records:
        fields, errors = normalize_record(rec, contract)
        rec['_fields'] = fields
        outcome = {'sheet': rec['sheet'], 'row': rec['row'],
                   'collection_record_id': fields.get('collection_record_id'),
                   'operation': fields.get('operation'), 'outcome': 'hold',
                   'canonical_id': None, 'doc_id': None, 'proposal': None,
                   'sidecar': {}, 'unsupported': [], 'errors': list(errors), 'warnings': []}
        cid = fields.get('collection_record_id')
        if fixture_authority and cid in (None, UNKNOWN):
            outcome['errors'].append('populated fixture row requires a collection_record_id')
            outcome['outcome'] = 'reject'
            outcomes.append(outcome)
            continue
        if cid in seen_ids:
            outcome['errors'].append(f'duplicate collection_record_id: {cid}')
            outcome['outcome'] = 'reject'
            outcomes.append(outcome)
            continue
        seen_ids.add(cid)
        if rec['sheet'] in ('15_Evidence', '16_Visuals', '17_Review', '11_Trends'):
            outcome['sidecar'] = {k: v for k, v in fields.items() if v is not None}
            outcome['outcome'] = 'noop'
            outcome['warnings'].append('collection-only sheet: retained in staging sidecar, no FFO proposal')
            for f in ('review_status', 'review_outcome', 'lifecycle_action_requested'):
                if fields.get(f):
                    outcome['warnings'].append(f'{f}: authority-claiming value ignored (AD-7)')
            outcomes.append(outcome)
            continue
        allocation = None
        if fixture_authority:
            try:
                allocation = _fixture_operation(
                    fixture_authority.grant, rec, fields, allocations, index, selected)
            except governance.GovernanceError as exc:
                outcome['errors'].append(str(exc))
                outcomes.append(outcome)
                continue
        planned = plan_record(rec, fields, index, contract, batch_proposed, base_manifest,
                              allocation=allocation)
        if allocation and planned['proposal']:
            planned['identity_resolution'] = 'approved variant' if allocation.parent else 'new concept'
            planned['sidecar']['reserved_aliases'] = list(allocation.aliases)
        elif fixture_authority and planned['outcome'] == 'update':
            planned['identity_resolution'] = 'existing-record update'
            planned['proposal'].pop('published_at', None)

        planned['errors'] = outcome['errors'] + planned['errors']
        if outcome['errors'] and planned['outcome'] != 'reject':
            planned['outcome'] = 'hold'
        outcomes.append(planned)
    if not fixture_authority:
        outcomes = _group_payload_records(raw_records, outcomes, index)
    # evidence: unknown refs hold; explicit doc#claim refs attach deterministically
    registry = {}
    governance_errors = []
    for rec in raw_records:
        if rec['sheet'] == '15_Evidence' and rec['_fields'].get('evidence_id'):
            evidence_id = rec['_fields']['evidence_id']
            if fixture_authority and evidence_id in registry:
                governance_errors.append(f'duplicate evidence ID: {evidence_id}')
            registry[evidence_id] = rec['_fields']
    for rec, out in zip(raw_records, outcomes):
        refs = rec['_fields'].get('evidence_refs') or []
        unknown = [r for r in refs if r not in registry]
        if unknown and out['outcome'] in ('create', 'update'):
            out['errors'].append(f'evidence refs not in batch registry (hold): {unknown}')
            out['outcome'] = 'hold'
        elif unknown:
            out['warnings'].append(f'evidence ref not in batch registry: {unknown}')
        claim_refs = [r for r in (rec['_fields'].get('related_records') or []) if isinstance(r, str) and '#' in r]
        if claim_refs and out.get('proposal') is not None and refs:
            if fixture_authority:
                out['errors'].append('fixture claim attachments require the exact claims CSV contract')
                out['outcome'] = 'hold'
                continue
            proposal = out['proposal']
            claims = {c.get('claim_id'): c for c in (proposal.get('claims') or [])}
            for cref in claim_refs:
                doc_part, _, claim_part = cref.partition('#')
                claim = claims.get(claim_part)
                if claim is None:
                    out['errors'].append(f'claim ref not found in proposal: {cref}')
                    out['outcome'] = 'hold'
                    continue
                ev_list = claim.setdefault('evidence', [])
                for ref in refs:
                    if ref not in registry:
                        continue
                    loc = registry[ref].get('locator') or ''
                    section = registry[ref].get('accessed_section') or ''
                    entry = {'kind': 'external', 'reference': loc, 'locator': section} if str(loc).startswith('http') else {'kind': 'local', 'doc_id': loc}
                    if entry not in ev_list:
                        ev_list.append(entry)
    if claims_csv is not None:
        if fixture_authority:
            required = {'collection_claim_ref', 'target_doc_id', 'claim_type', 'statement',
                        'support', 'evidence_ids', 'conditions', 'limitations', 'uncertainty',
                        'disposition'}
            claim_rows = []
            try:
                reader = csv.DictReader(io.StringIO(claims_data.decode('utf-8-sig'), newline=''), strict=True)
                header = reader.fieldnames or []
                if len(header) != len(required) or set(header) != required:
                    governance_errors.append('invalid fixture claims CSV header')
                else:
                    claim_rows = list(reader)
            except (UnicodeError, csv.Error):
                governance_errors.append('invalid fixture claims CSV encoding or syntax')
        else:
            with Path(claims_csv).open(newline='', encoding='utf-8') as fh:
                claim_rows = list(csv.DictReader(fh))
        report['claims'] = apply_claims_csv(outcomes, claim_rows, registry, fixture_only=bool(fixture_authority))
    # visuals: attempt existing VisualAsset model validation (metadata-only rows hold honestly)
    try:
        from app.data.ffo.visual_references import VisualAsset
    except Exception:  # pragma: no cover
        VisualAsset = None
    if VisualAsset is not None:
        for rec, out in zip(raw_records, outcomes):
            if rec['sheet'] != '16_Visuals':
                continue
            f = rec['_fields']
            try:
                VisualAsset(asset_id=f.get('visual_ref_id') or 'VIS-?', viewpoint=f.get('view_angle') or 'unknown',
                            file=f.get('asset_location') or '', annotation_review='pending')
            except Exception as exc:
                out['errors'].append(f'visual manifest validation failed: {type(exc).__name__}')
                out['warnings'].append('visual row retained as collection-only metadata (manifest conversion incomplete)')
    # candidate-snapshot cross-validation
    snapshot_base = effective.values() if fixture_authority else docs
    snapshot = {d['doc_id']: deepcopy(d) for d in snapshot_base if d.get('doc_id')}
    for out in outcomes:
        if out.get('proposal') is not None and out['proposal'].get('doc_id'):
            snapshot[out['proposal']['doc_id']] = out['proposal']
    snap_errors = validate_snapshot(list(snapshot.values()))
    for out in outcomes:
        doc_id = (out.get('proposal') or {}).get('doc_id') if out.get('proposal') else out.get('doc_id')
        if doc_id and doc_id in snap_errors and out['outcome'] in ('create', 'update'):
            out['errors'].extend(f'snapshot: {e}' for e in snap_errors[doc_id])
            out['outcome'] = 'hold'
    report['snapshot_errors'] = snap_errors
    # validation of proposals via existing validator
    for out in outcomes:
        if out.get('proposal') is not None:
            errs = ffo_corpus.validate_document(out['proposal'])
            if errs:
                out['errors'].extend(f'validation: {e}' for e in errs)
                if out['outcome'] in ('create', 'update'):
                    out['outcome'] = 'hold'
    # multiple independent proposals for one document = conflict (grouped palette/formula merges are single proposals)
    by_doc: dict[str, list] = defaultdict(list)
    for o in outcomes:
        if o.get('proposal') is not None and o['proposal'].get('doc_id'):
            by_doc[o['proposal']['doc_id']].append(o)
    for doc_id, group in by_doc.items():
        if len(group) > 1:
            for o in group[1:]:
                o['errors'].append(f'multiple proposals for document {doc_id} in batch (conflict)')
                o['outcome'] = 'conflict'
    if fixture_authority:
        governance_errors.extend(_fixture_validate(outcomes, report, snapshot))
        if contract_inputs != _fixture_contract_inputs() or binding_key != build_base_manifest(
            ffo_corpus.load_documents()
        )['manifest_digest']:
            governance_errors.append('contract or authoritative base changed during planning')
        report['governance_errors'] = governance_errors
    counts = collections.Counter(o['outcome'] for o in outcomes)
    report['summary'] = dict(counts)
    report['records'] = [{k: v for k, v in o.items() if k != 'proposal'} | {'has_proposal': o.get('proposal') is not None} for o in outcomes]
    if stage_dir is not None:
        if fixture_authority:
            report['staged'] = _stage_fixture(fixture_authority, binding_key, report, outcomes, _fixture_commit)
        else:
            report['staged'] = stage_batch(stage_dir, report, outcomes, wb)
    return report


def stage_batch(stage_dir: Path, report: dict, outcomes: list[dict], wb: dict) -> dict:
    stage_dir = Path(stage_dir).resolve()
    if any((root / '.gg3.lock').exists() for root in (stage_dir, *stage_dir.parents)):
        raise IngestError('legacy staging cannot write inside a protected staging root')
    corpus_dir = (ROOT / 'backend' / 'app' / 'data' / 'ffo' / 'knowledge').resolve()
    if stage_dir == corpus_dir or corpus_dir in stage_dir.parents:
        raise IngestError('staging directory must be outside the authoritative corpus tree')
    # junction/symlink guard on existing components
    probe = stage_dir
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    if probe.is_symlink():
        raise IngestError('staging path traverses a symlink/junction')
    batch_id = report['batch_id']
    final = stage_dir / batch_id
    if final.exists():
        existing = json.loads((final / 'report.json').read_text(encoding='utf-8')) if (final / 'report.json').exists() else {}
        return {'batch_id': batch_id, 'path': str(final), 'status': 'existing', 'previous_summary': existing.get('summary')}
    blocking = [o for o in outcomes if o['outcome'] not in ('create', 'update', 'noop')]
    if blocking:
        return {'batch_id': batch_id, 'path': None, 'status': 'not-staged-blocking-outcomes-present',
                'blocking_counts': dict(collections.Counter(o['outcome'] for o in blocking))}
    tmp = stage_dir / f'.tmp-{batch_id}'
    tmp.mkdir(parents=True, exist_ok=True)
    rec_dir = tmp / 'records'
    rec_dir.mkdir(exist_ok=True)
    sidecar = []
    for out in outcomes:
        if out.get('proposal') is not None:
            safe = SAFE_NAME.sub('_', str(out.get('doc_id') or out.get('collection_record_id') or 'record'))
            (rec_dir / f'{safe}.json').write_text(json.dumps(out['proposal'], indent=1, ensure_ascii=False), encoding='utf-8')
        if out.get('sidecar'):
            sidecar.append({'sheet': out['sheet'], 'row': out['row'],
                            'collection_record_id': out.get('collection_record_id'), 'sidecar': out['sidecar']})
    (tmp / 'sidecar.json').write_text(json.dumps(sidecar, indent=1, ensure_ascii=False), encoding='utf-8')
    public_report = {k: v for k, v in report.items() if k != 'staged'}
    (tmp / 'report.json').write_text(json.dumps(public_report, indent=1, ensure_ascii=False), encoding='utf-8')
    tmp.replace(final)
    return {'batch_id': batch_id, 'path': str(final), 'status': 'staged'}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description='KE4.1 offline Excel-to-FFO importer (dry-run by default; never writes the corpus).')
    ap.add_argument('workbook', help='path to Fansivibe_Knowledge_Master.xlsx (or compatible workbook)')
    ap.add_argument('--stage', metavar='DIR', help='explicitly stage proposals to this directory (outside the corpus)')
    ap.add_argument('--report', metavar='PATH', help='write machine-readable JSON report to this file')
    ap.add_argument('--json', action='store_true', help='print machine-readable JSON report to stdout')
    ap.add_argument('--base-manifest', metavar='PATH', help='prepared base-content binding manifest (required for updates)')
    ap.add_argument('--emit-base-manifest', metavar='PATH', help='write a fresh base binding manifest for the current corpus and exit')
    ap.add_argument('--claims-csv', metavar='PATH', help='optional collection claims CSV (explicit doc#claim draft attachments)')
    args = ap.parse_args(argv)
    if args.emit_base_manifest:
        manifest = build_base_manifest(ffo_corpus.load_documents())
        Path(args.emit_base_manifest).write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding='utf-8')
        print(f"base manifest written: {args.emit_base_manifest} (digest {manifest['manifest_digest'][:16]}…)")
        return 0
    try:
        base_manifest = load_base_manifest(Path(args.base_manifest)) if args.base_manifest else None
        report = run_import(Path(args.workbook), Path(args.stage) if args.stage else None, base_manifest,
                            Path(args.claims_csv) if args.claims_csv else None)
    except IngestError as exc:
        print(f'REJECTED: {exc}')
        return 1
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')
    if args.json:
        print(json.dumps(report, indent=1, ensure_ascii=False))
    else:
        print(f"batch {report['batch_id']}  workbook_sha256={report['workbook_sha256'][:16]}…")
        print(f"base corpus: {report['base_corpus']['documents']} docs")
        print('summary:', report.get('summary'))
        if report.get('contract_errors'):
            print('contract errors:', report['contract_errors'])
        for r in report['records']:
            extra = f" errors={r['errors']}" if r['errors'] else ''
            print(f"  {r['sheet']} row {r['row']} [{r.get('operation')}] -> {r['outcome']}{extra}")
        if report.get('staged'):
            print('staged:', report['staged'])
    blocked = any(r['outcome'] in ('reject', 'conflict') for r in report['records']) or bool(report.get('contract_errors'))
    return 2 if blocked else 0
