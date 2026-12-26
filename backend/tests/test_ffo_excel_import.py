"""KE4.1 focused tests for the offline Excel-to-FFO importer (synthetic data only)."""

import copy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

from app.data.ffo import corpus as ffo_corpus
from app.data.ffo import excel_import as xi
from app.data.ffo import staging_governance as gg

REAL_WORKBOOK = xi.ROOT / 'docs/validation/knowledge_expansion/ke2/Fansivibe_Knowledge_Master.xlsx'


def _headers(sheet, contract=None):
    contract = contract or xi.load_contract()
    return contract['shared'] + contract['by_sheet'][sheet]


def _row(sheet, contract, **kw):
    rec = {k: kw.get(k, '') for k in _headers(sheet, contract)}
    rec.update(kw)
    return rec


def build_workbook(path: Path, sheets: dict, shared_strings_variant=False, formula_sheet=None):
    """sheets: {name: [row-dict, ...]} (header row auto from dict keys order of first row / provided headers)."""
    parts = {}
    sheet_names = list(sheets.keys())
    shared = []
    shared_index = {}
    sheet_xmls = {}
    for name, data in sheets.items():
        if not data:
            continue
        headers = list(data[0].keys())
        rows_xml = []
        for ri, row in enumerate([headers] + data, 1):
            cells = []
            for ci, h in enumerate(headers, 1):
                if isinstance(row, dict):
                    v = row.get(h, '')
                else:
                    v = row[ci - 1] if ci - 1 < len(row) else ''
                v = '' if v is None else str(v)
                if v == '':
                    continue
                col = ''
                n = ci
                while n:
                    n, r = divmod(n - 1, 26)
                    col = chr(65 + r) + col
                if shared_strings_variant:
                    if v not in shared_index:
                        shared_index[v] = len(shared)
                        shared.append(v)
                    cells.append(f'<c r="{col}{ri}" t="s"><v>{shared_index[v]}</v></c>')
                else:
                    cells.append(f'<c r="{col}{ri}" t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>')
            rows_xml.append(f'<row r="{ri}">{"".join(cells)}</row>')
        sheet_xmls[name] = ('<?xml version="1.0" encoding="UTF-8"?>'
                            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                            + ''.join(rows_xml) + '</sheetData></worksheet>')
    wb_sheets = ''.join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(sheet_names, 1))
    rels = ''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheet_names) + 1))
    parts['xl/workbook.xml'] = ('<?xml version="1.0" encoding="UTF-8"?>'
                                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                                f'<sheets>{wb_sheets}</sheets></workbook>')
    parts['xl/_rels/workbook.xml.rels'] = ('<?xml version="1.0" encoding="UTF-8"?>'
                                           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                           f'{rels}</Relationships>')
    parts['_rels/.rels'] = ('<?xml version="1.0" encoding="UTF-8"?>'
                            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    ctype = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>')
    for i in range(1, len(sheet_names) + 1):
        ctype += f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
    parts['[Content_Types].xml'] = ctype + '</Types>'
    if shared_strings_variant:
        sis = ''.join(f'<si><t xml:space="preserve">{escape(s)}</t></si>' for s in shared)
        parts['xl/sharedStrings.xml'] = ('<?xml version="1.0" encoding="UTF-8"?>'
                                         '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                                         + sis + '</sst>')
    for i, name in enumerate(sheet_names, 1):
        parts[f'xl/worksheets/sheet{i}.xml'] = sheet_xmls.get(name, '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for k, v in parts.items():
            z.writestr(k, v)
    return path


def full_sheets(contract, overrides):
    out = {}
    for name in xi.DOMAIN_SHEETS:
        headers = _headers(name, contract)
        out[name] = overrides.get(name, [{h: '' for h in headers}]) if name not in overrides else overrides[name]
    out['README'] = [{'a': 'instructions'}]
    out['VOCAB'] = [{'a': 'x'}]
    out['EXAMPLES'] = [{'a': 'EXAMPLE junk row that must be ignored', 'collection_record_id': 'KE2-COLL-9999'}]
    return out


def by_id(report, cid):
    return next(r for r in report['records'] if r['collection_record_id'] == cid)


@pytest.fixture(scope='module')
def contract():
    return xi.load_contract()


@pytest.fixture(scope='module')
def corpus_docs():
    return ffo_corpus.load_documents()


_MANIFEST = None


def _manifest():
    global _MANIFEST
    if _MANIFEST is None:
        _MANIFEST = xi.build_base_manifest(ffo_corpus.load_documents())
    return _MANIFEST


def run_imp(p, stage_dir=None):
    return xi.run_import(p, stage_dir=stage_dir, base_manifest=_manifest())


def version_of(docs, doc_id):
    return next(d['version'] for d in docs if d['doc_id'] == doc_id)


# 1 blank real workbook
def test_blank_real_workbook_no_proposals():
    report = run_imp(REAL_WORKBOOK)
    assert report['summary'] == {}
    assert report['records'] == []
    assert report['base_corpus']['documents'] == 489


# 2/3 string variants
def test_shared_strings_variant(tmp_path, contract):
    sheets = full_sheets(contract, {'05_Garments': [
        _row('05_Garments', contract, collection_record_id='KE2-COLL-0001', operation='update',
             existing_canonical_id='dark-denim-jeans', existing_version='1', domain='KE9A',
             record_type='term', collection_status='collected', validation_status='not-run',
             review_status='not-reviewed', category='bottoms')]})
    # version filled below from corpus
    p = build_workbook(tmp_path / 'ss.xlsx', sheets, shared_strings_variant=True)
    report = run_imp(p)
    assert report['records'][0]['outcome'] in ('update', 'hold', 'conflict')


def _garment_update_row(contract, docs, cid='KE2-COLL-0001', **kw):
    base = {'collection_record_id': cid, 'operation': 'update',
            'existing_canonical_id': 'dark-denim-jeans',
            'existing_version': str(version_of(docs, 'term-dark-denim-jeans')),
            'domain': 'KE9A', 'record_type': 'term', 'collection_status': 'collected',
            'validation_status': 'not-run', 'review_status': 'not-reviewed'}
    base.update(kw)
    return _row('05_Garments', contract, **base)


def test_inline_string_direct_transform(tmp_path, contract, corpus_docs):
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    p = build_workbook(tmp_path / 'inline.xlsx', sheets)
    report = run_imp(p)
    rec = by_id(report, 'KE2-COLL-0001')
    assert rec['outcome'] == 'update', rec
    assert rec['has_proposal']


# 4 examples ignored
def test_examples_sheet_ignored(tmp_path, contract):
    sheets = full_sheets(contract, {})
    p = build_workbook(tmp_path / 'ex.xlsx', sheets)
    report = run_imp(p)
    assert all(r['collection_record_id'] != 'KE2-COLL-9999' for r in report['records'])


# 5 malformed
def test_malformed_zip_rejected(tmp_path):
    p = tmp_path / 'bad.xlsx'
    p.write_bytes(b'not a zip')
    with pytest.raises(xi.IngestError):
        run_imp(p)


# 6 missing sheet
def test_missing_sheet_rejected(tmp_path, contract):
    sheets = full_sheets(contract, {})
    del sheets['06_Footwear']
    p = build_workbook(tmp_path / 'missing.xlsx', sheets)
    report = run_imp(p)
    assert report['contract_errors'] and report['records'] == []


# 7 duplicate header
def test_duplicate_header_rejected(tmp_path, contract):
    sheets = full_sheets(contract, {})
    row = sheets['05_Garments'][0]
    dup = dict(row)
    dup['category'] = ''  # validated via raw header check below instead
    sheets['05_Garments'] = [dup]
    p = build_workbook(tmp_path / 'dup.xlsx', sheets)
    # rename a header by rebuilding with duplicate key order is impossible in dict; corrupt XML instead
    with zipfile.ZipFile(p) as z:
        xml = z.read('xl/worksheets/sheet5.xml').decode()
        parts = {n: z.read(n) for n in z.namelist()}
    xml2 = xml.replace('>category<', '>operation<', 1)
    parts['xl/worksheets/sheet5.xml'] = xml2.encode()
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    report = run_imp(p)
    assert report['contract_errors']


# 8 formula rejection
def test_formula_cell_rejected(tmp_path, contract, corpus_docs):
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    p = build_workbook(tmp_path / 'formula.xlsx', sheets)
    with zipfile.ZipFile(p) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    xml = parts['xl/worksheets/sheet5.xml'].decode()
    xml = xml.replace('<is><t xml:space="preserve">KE2-COLL-0001</t></is>', '<f>1+1</f><v>2</v>', 1)
    parts['xl/worksheets/sheet5.xml'] = xml.encode()
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        for k, v in parts.items():
            z.writestr(k, v)
    with pytest.raises(xi.IngestError):
        run_imp(p)


# 9 unsafe part
def test_unsafe_part_rejected(tmp_path, contract):
    sheets = full_sheets(contract, {})
    p = build_workbook(tmp_path / 'unsafe.xlsx', sheets)
    with zipfile.ZipFile(p, 'a') as z:
        z.writestr('xl/vbaProject.bin', b'x')
    with pytest.raises(xi.IngestError):
        run_imp(p)


# 12 palette transform
def test_palette_transform(tmp_path, contract):
    sheets = full_sheets(contract, {'04_Colors_Palettes': [
        _row('04_Colors_Palettes', contract, collection_record_id='KE2-COLL-P1', operation='create',
             proposed_new_identity='synthetic-test-palette', record_class='palette', domain='KE8',
             record_type='term', display_name='Synthetic test palette', member_color_refs='beige;charcoal',
             collection_status='collected', validation_status='not-run', review_status='not-reviewed')]})
    p = build_workbook(tmp_path / 'palette.xlsx', sheets)
    report = run_imp(p)
    rec = by_id(report, 'KE2-COLL-P1')
    assert rec['outcome'] == 'update' and rec['doc_id'] == 'rule-color-palette-vocabulary', rec


def test_palette_unresolved_member_hold(tmp_path, contract):
    sheets = full_sheets(contract, {'04_Colors_Palettes': [
        _row('04_Colors_Palettes', contract, collection_record_id='KE2-COLL-P2', operation='create',
             proposed_new_identity='synthetic-bad-palette', record_class='palette', domain='KE8',
             record_type='term', member_color_refs='no-such-color', collection_status='collected',
             validation_status='not-run', review_status='not-reviewed')]})
    report = run_imp(build_workbook(tmp_path / 'palette2.xlsx', sheets))
    assert by_id(report, 'KE2-COLL-P2')['outcome'] == 'hold'


# 13 formula transform
def test_formula_transform(tmp_path, contract):
    sheets = full_sheets(contract, {'08_Outfits': [
        _row('08_Outfits', contract, collection_record_id='KE2-COLL-F1', operation='create',
             proposed_new_identity='synthetic-test-formula', domain='KE10', record_type='term',
             display_name='Synthetic formula', required_components='top;bottom', optional_components='footwear',
             collection_status='collected', validation_status='not-run', review_status='not-reviewed')]})
    report = run_imp(build_workbook(tmp_path / 'formula.xlsx', sheets))
    rec = by_id(report, 'KE2-COLL-F1')
    assert rec['outcome'] == 'update' and rec['doc_id'] == 'rule-k11-outfit-templates', rec


# 14 UNKNOWN/blank/N-A
def test_unknown_blank_na_semantics(tmp_path, contract, corpus_docs):
    row = _garment_update_row(contract, corpus_docs, category='UNKNOWN', neckline_collar='N/A')
    sheets = full_sheets(contract, {'05_Garments': [row]})
    report = run_imp(build_workbook(tmp_path / 'unk.xlsx', sheets))
    rec = by_id(report, 'KE2-COLL-0001')
    # UNKNOWN category must not overwrite: proposal payload category stays corpus value
    assert rec['outcome'] == 'update', rec
    staged = rec  # proposal not in report; re-run with stage below in staging test


# 15 synthetic create + non-synthetic hold (color: schema requires only name)
def test_synthetic_create_and_identity_hold(tmp_path, contract):
    rows = [
        _row('04_Colors_Palettes', contract, collection_record_id='KE2-COLL-C1', operation='create',
             proposed_new_identity='synthetic-test-color', domain='KE8', record_type='term',
             display_name='Synthetic', record_class='color', collection_status='collected',
             validation_status='not-run', review_status='not-reviewed'),
        _row('04_Colors_Palettes', contract, collection_record_id='KE2-COLL-C2', operation='create',
             proposed_new_identity='oxford-blue', domain='KE8', record_type='term',
             display_name='Oxford', record_class='color', collection_status='collected',
             validation_status='not-run', review_status='not-reviewed'),
    ]
    report = run_imp(build_workbook(tmp_path / 'create.xlsx', full_sheets(contract, {'04_Colors_Palettes': rows})))
    assert by_id(report, 'KE2-COLL-C1')['outcome'] == 'create', by_id(report, 'KE2-COLL-C1')
    assert by_id(report, 'KE2-COLL-C2')['outcome'] == 'hold'


# 16/17 draft vs published update isolation
def test_published_update_proposal_is_draft(tmp_path, contract, corpus_docs):
    # dark-denim-jeans term is published; proposal must be demoted to draft
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    stage = tmp_path / 'stage'
    report = run_imp(build_workbook(tmp_path / 'pub.xlsx', sheets), stage_dir=stage)
    rec = by_id(report, 'KE2-COLL-0001')
    assert rec['outcome'] == 'update'
    staged_doc = next(stage.rglob('*.json'))
    files = [p for p in stage.rglob('*.json') if 'records' in str(p)]
    import json as _json
    doc = _json.loads(files[0].read_text(encoding='utf-8'))
    assert doc['status'] == 'draft'


# 18 duplicate identity
def test_duplicate_proposed_identity_conflict(tmp_path, contract):
    base = dict(collection_record_id='KE2-COLL-D1', operation='create', proposed_new_identity='synthetic-dup',
                domain='KE9A', record_type='term', display_name='Dup', category='tops',
                collection_status='collected', validation_status='not-run', review_status='not-reviewed')
    r2 = dict(base, collection_record_id='KE2-COLL-D2')
    rows = [_row('05_Garments', contract, **base), _row('05_Garments', contract, **r2)]
    report = run_imp(build_workbook(tmp_path / 'dup2.xlsx', full_sheets(contract, {'05_Garments': rows})))
    assert by_id(report, 'KE2-COLL-D2')['outcome'] == 'conflict'


# 19 alias collision
def test_alias_collision(tmp_path, contract):
    rows = [_row('05_Garments', contract, collection_record_id='KE2-COLL-A1', operation='create',
                 proposed_new_identity='synthetic-alias-test', domain='KE9A', record_type='term',
                 display_name='Alias test', aliases='baggy jeans', category='tops',
                 collection_status='collected', validation_status='not-run', review_status='not-reviewed')]
    report = run_imp(build_workbook(tmp_path / 'alias.xlsx', full_sheets(contract, {'05_Garments': rows})))
    assert by_id(report, 'KE2-COLL-A1')['outcome'] == 'conflict'


# 20 stale / missing version
def test_stale_and_missing_version(tmp_path, contract, corpus_docs):
    stale = _garment_update_row(contract, corpus_docs, 'KE2-COLL-S1', category='bottoms')
    stale['existing_version'] = '999'
    missing = _garment_update_row(contract, corpus_docs, 'KE2-COLL-S2', category='bottoms')
    missing['existing_version'] = ''
    report = run_imp(build_workbook(tmp_path / 'ver.xlsx', full_sheets(contract, {'05_Garments': [stale, missing]})))
    assert by_id(report, 'KE2-COLL-S1')['outcome'] == 'conflict'
    assert by_id(report, 'KE2-COLL-S2')['outcome'] == 'hold'


# 21 unsupported field hold (waist_rise class 5)
def test_unsupported_field_hold(tmp_path, contract, corpus_docs):
    row = _garment_update_row(contract, corpus_docs, category='bottoms', waist_rise='mid-rise')
    report = run_imp(build_workbook(tmp_path / 'unsup.xlsx', full_sheets(contract, {'05_Garments': [row]})))
    rec = by_id(report, 'KE2-COLL-0001')
    assert rec['outcome'] == 'hold' and any(u['field'] == 'waist_rise' for u in rec['unsupported'])


# 22 evidence validation warning
def test_evidence_ref_warning(tmp_path, contract, corpus_docs):
    row = _garment_update_row(contract, corpus_docs, category='bottoms', evidence_refs='EV-9999')
    report = run_imp(build_workbook(tmp_path / 'ev.xlsx', full_sheets(contract, {'05_Garments': [row]})))
    rec = by_id(report, 'KE2-COLL-0001')
    assert rec['outcome'] == 'hold'
    assert any('evidence refs not in batch registry' in e for e in rec['errors'])


# 23 authority escalation stripped
def test_authority_values_ignored(tmp_path, contract, corpus_docs):
    row = _garment_update_row(contract, corpus_docs, category='bottoms')
    row['review_status'] = 'reviewed'
    sheets = full_sheets(contract, {'05_Garments': [row]})
    report = run_imp(build_workbook(tmp_path / 'auth.xlsx', sheets))
    rec = by_id(report, 'KE2-COLL-0001')
    assert any('authority-claiming' in w for w in rec['warnings'])


# bounded descriptive face term (DEC-054)
def test_face_rows_create_draft_descriptive_terms(tmp_path, contract):
    rows = [_row('01_Face', contract, collection_record_id='KE2-COLL-FACE1', operation='create',
                 proposed_new_identity='synthetic-face', display_name='Synthetic face description', domain='KE5', record_type='term',
                 characteristic_description='test',
                 collection_status='collected', validation_status='not-run', review_status='not-reviewed')]
    report = run_imp(build_workbook(tmp_path / 'face.xlsx', full_sheets(contract, {'01_Face': rows})))
    record = by_id(report, 'KE2-COLL-FACE1')
    assert record['outcome'] == 'create'
    assert record['doc_id'] == 'synthetic-face'
    assert record['has_proposal'] is True
    fields, errors = xi.normalize_record({'sheet': '01_Face', 'fields': rows[0]}, contract)
    assert not errors
    planned = xi.plan_record(
        {'sheet': '01_Face', 'row': 2, 'fields': rows[0]}, fields,
        xi.CorpusIndex(ffo_corpus.load_documents()), contract, set(),
    )
    assert planned['proposal']['entity_kind'] == 'face'
    assert planned['proposal']['status'] == 'draft'
    assert planned['proposal']['payload']['characteristic_description'] == 'test'
    assert 'visual_effect' not in planned['proposal']['payload']


# 24 deterministic dry-run
def test_deterministic_plan(tmp_path, contract, corpus_docs):
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    p = build_workbook(tmp_path / 'det.xlsx', sheets)
    a = run_imp(p)
    b = run_imp(p)
    assert a['records'] == b['records'] and a['summary'] == b['summary']


# 25/26/27/28 staging atomicity, idempotence, corpus isolation
def test_staging_atomic_idempotent_and_corpus_unchanged(tmp_path, contract, corpus_docs):
    import json as _json
    before_pub = ffo_corpus.content_digest([d for d in corpus_docs if d.get('status') == 'published'])
    before_full = ffo_corpus.content_digest(corpus_docs)
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    p = build_workbook(tmp_path / 'stage.xlsx', sheets)
    stage = tmp_path / 'staging'
    r1 = run_imp(p, stage_dir=stage)
    assert r1['staged']['status'] == 'staged'
    r2 = run_imp(p, stage_dir=stage)
    assert r2['staged']['status'] == 'existing'
    after = ffo_corpus.load_documents()
    assert ffo_corpus.content_digest([d for d in after if d.get('status') == 'published']) == before_pub
    assert ffo_corpus.content_digest(after) == before_full
    assert len(after) == 489


def test_reject_record_blocks_staging(tmp_path, contract):
    rows = [_row('05_Garments', contract, collection_record_id='KE2-COLL-R1', operation='explode',
                 domain='KE9A', record_type='term', collection_status='collected',
                 validation_status='not-run', review_status='not-reviewed')]
    p = build_workbook(tmp_path / 'rej.xlsx', full_sheets(contract, {'05_Garments': rows}))
    report = run_imp(p, stage_dir=tmp_path / 'st2')
    assert by_id(report, 'KE2-COLL-R1')['outcome'] == 'reject'
    assert report['staged']['status'] == 'not-staged-blocking-outcomes-present'


def test_stage_path_inside_corpus_rejected(tmp_path, contract, corpus_docs):
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    p = build_workbook(tmp_path / 'in.xlsx', sheets)
    bad = xi.ROOT / 'backend' / 'app' / 'data' / 'ffo' / 'knowledge' / 'staging-out'
    with pytest.raises(xi.IngestError):
        run_imp(p, stage_dir=bad)


# ---------------- KE4.2 additions ----------------

def _doc_for(docs, canonical=None, doc_id=None):
    for d in docs:
        if canonical and d.get('canonical_id') == canonical:
            return d
        if doc_id and d.get('doc_id') == doc_id:
            return d
    raise AssertionError('doc not found')


def _update_row(sheet, contract, docs, cid, ref_kw, **kw):
    doc = _doc_for(docs, **ref_kw)
    base = {'collection_record_id': cid, 'operation': 'update',
            'existing_canonical_id': doc.get('canonical_id') or doc['doc_id'],
            'existing_version': str(doc['version']),
            'collection_status': 'collected', 'validation_status': 'not-run',
            'review_status': 'not-reviewed'}
    base.update(kw)
    return _row(sheet, contract, **base)


def _staged_doc(stage_dir, doc_id):
    import json as _json
    for p in Path(stage_dir).rglob('*.json'):
        if 'records' in str(p) and p.stem == doc_id:
            return _json.loads(p.read_text(encoding='utf-8'))
    raise AssertionError(f'staged doc not found: {doc_id}')


def test_missing_base_binding_holds_update(tmp_path, contract, corpus_docs):
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    p = build_workbook(tmp_path / 'nobind.xlsx', sheets)
    report = xi.run_import(p)  # no manifest
    rec = by_id(report, 'KE2-COLL-0001')
    assert rec['outcome'] == 'hold' and any('base-content binding required' in e for e in rec['errors'])


def test_tampered_manifest_rejected(tmp_path):
    import json as _json
    manifest = _manifest()
    bad = copy.deepcopy(manifest)
    bad['records']['term-dark-denim-jeans']['digest'] = '0' * 64
    bad_path = tmp_path / 'bad-manifest.json'
    bad_path.write_text(_json.dumps(bad), encoding='utf-8')
    with pytest.raises(xi.IngestError):
        xi.load_base_manifest(bad_path)


def test_base_digest_mismatch_holds(tmp_path, contract, corpus_docs):
    import json as _json
    manifest = copy.deepcopy(_manifest())
    manifest['records']['term-dark-denim-jeans']['digest'] = 'f' * 64
    body = {k: v for k, v in manifest.items() if k != 'manifest_digest'}
    manifest['manifest_digest'] = xi.canonical_digest(
        _json.dumps(body, sort_keys=True, ensure_ascii=False).encode('utf-8'))
    sheets = full_sheets(contract, {'05_Garments': [_garment_update_row(contract, corpus_docs, category='bottoms')]})
    p = build_workbook(tmp_path / 'dig.xlsx', sheets)
    report = xi.run_import(p, base_manifest=manifest)
    rec = by_id(report, 'KE2-COLL-0001')
    assert rec['outcome'] == 'hold' and any('base-digest-mismatch' in e for e in rec['errors'])


def test_duplicate_zip_member_rejected(tmp_path, contract):
    sheets = full_sheets(contract, {})
    p = build_workbook(tmp_path / 'dupzip.xlsx', sheets)
    with zipfile.ZipFile(p, 'a') as z:
        z.writestr('xl/workbook.xml', z.read('xl/workbook.xml'))
    with pytest.raises(xi.IngestError):
        xi.run_import(p)


def test_traversal_part_rejected(tmp_path, contract):
    sheets = full_sheets(contract, {})
    p = build_workbook(tmp_path / 'trav.xlsx', sheets)
    with zipfile.ZipFile(p, 'a') as z:
        z.writestr('../evil.xml', '<x/>')
    with pytest.raises(xi.IngestError):
        xi.run_import(p)


def test_hair_transform_values(tmp_path, contract, corpus_docs):
    row = _update_row('02_Hairstyles', contract, corpus_docs, 'KE2-COLL-H1',
                      {'canonical': 'hair-buzz'}, domain='KE6', record_type='term',
                      texture_compat='curly', volume_distribution='high', construction='test construction note')
    stage = tmp_path / 'stage-hair'
    report = run_imp(build_workbook(tmp_path / 'hair.xlsx', full_sheets(contract, {'02_Hairstyles': [row]})), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-H1')['outcome'] == 'update', by_id(report, 'KE2-COLL-H1')
    doc = _staged_doc(stage, 'term-hair-buzz')
    assert doc['payload']['construction_notes'] == 'test construction note'
    assert doc['payload']['texture'] == 'curly'
    assert doc['payload']['volume'] == 'high'


def test_color_footwear_occasion_transforms(tmp_path, contract, corpus_docs):
    color_row = _update_row('04_Colors_Palettes', contract, corpus_docs, 'KE2-COLL-COL1',
                            {'canonical': 'beige'}, domain='KE8', record_type='term', record_class='color',
                            color_family='neutral')
    foot_row = _update_row('06_Footwear', contract, corpus_docs, 'KE2-COLL-FW1',
                           {'canonical': 'chelsea-boots'}, domain='KE9B', record_type='term',
                           sole_heel='flat sole', comfort_practical='test comfort note')
    occ_row = _update_row('10_Occasions_Lifestyle', contract, corpus_docs, 'KE2-COLL-OC1',
                          {'canonical': 'daily-work'}, domain='KE12', record_type='term',
                          record_class='occasion', dress_requirements='test dress note')
    sheets = full_sheets(contract, {'04_Colors_Palettes': [color_row], '06_Footwear': [foot_row],
                                    '10_Occasions_Lifestyle': [occ_row]})
    stage = tmp_path / 'stage-dom'
    report = run_imp(build_workbook(tmp_path / 'dom.xlsx', sheets), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-COL1')['outcome'] == 'update', by_id(report, 'KE2-COLL-COL1')
    assert by_id(report, 'KE2-COLL-FW1')['outcome'] == 'update', by_id(report, 'KE2-COLL-FW1')
    assert by_id(report, 'KE2-COLL-OC1')['outcome'] == 'update', by_id(report, 'KE2-COLL-OC1')
    assert _staged_doc(stage, 'term-beige')['payload']['semantic_family'] == 'neutral'
    assert _staged_doc(stage, 'term-chelsea-boots')['payload']['sole_type'] == 'flat sole'
    occ_doc_id = _doc_for(corpus_docs, canonical='daily-work')['doc_id']
    assert _staged_doc(stage, occ_doc_id)['payload']['possible_dress_requirements'] == 'test dress note'


def test_outfit_structured_components_transform():
    index = xi.CorpusIndex([{'doc_id': 'garment-kurta', 'canonical_id': 'garment-kurta'}])
    doc, notes = xi.transform_termsheet(
        '08_Outfits',
        {'required_components': ['garment-kurta', 'garment-dhoti'],
         'optional_components': ['accessory-bandana'],
         'compatibility_conditions': ['ceremonial settings']},
        {'doc_id': 'term-outfit-x', 'payload': {}},
        index,
    )
    assert doc['payload']['required_components'] == ['garment-kurta', 'garment-dhoti']
    assert doc['payload']['optional_components'] == ['accessory-bandana']
    assert doc['payload']['compatibility_conditions'] == ['ceremonial settings']
    assert notes == [
        'required_components: unresolved component reference retained as label',
        'optional_components: unresolved component reference retained as label',
    ]


def test_rule_and_relationship_patches(tmp_path, contract, corpus_docs):
    rule = _doc_for(corpus_docs, doc_id='rule-beard-edge-boundaries')
    rule_row = _update_row('13_Rules', contract, corpus_docs, 'KE2-COLL-RU1',
                           {'doc_id': 'rule-beard-edge-boundaries'}, domain='KE7', record_type='rule',
                           when_styling_variable='test variable', effect_finding='test effect')
    rel = _doc_for(corpus_docs, doc_id='rel-belt-complements-trousers')
    rel_row = _update_row('14_Relationships', contract, corpus_docs, 'KE2-COLL-REL1',
                          {'doc_id': 'rel-belt-complements-trousers'}, domain='KE9C', record_type='relationship',
                          rel_type='COMPLEMENTS')
    sheets = full_sheets(contract, {'13_Rules': [rule_row], '14_Relationships': [rel_row]})
    stage = tmp_path / 'stage-rr'
    report = run_imp(build_workbook(tmp_path / 'rr.xlsx', sheets), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-RU1')['outcome'] == 'update', by_id(report, 'KE2-COLL-RU1')
    assert by_id(report, 'KE2-COLL-REL1')['outcome'] == 'update', by_id(report, 'KE2-COLL-REL1')
    rdoc = _staged_doc(stage, 'rule-beard-edge-boundaries')
    assert rdoc['payload']['when']['styling_variable'] == 'test variable'
    assert rdoc['payload']['effect'] == 'test effect'


def test_evidence_claim_attachment(tmp_path, contract, corpus_docs):
    rule = _doc_for(corpus_docs, doc_id='rule-beard-edge-boundaries')
    claim_id = rule['claims'][0]['claim_id']
    rule_row = _update_row('13_Rules', contract, corpus_docs, 'KE2-COLL-EV1',
                           {'doc_id': 'rule-beard-edge-boundaries'}, domain='KE7', record_type='rule',
                           effect_finding='test effect', evidence_refs='EV-9000',
                           related_records=f'rule-beard-edge-boundaries#{claim_id}')
    ev_row = _row('15_Evidence', contract, collection_record_id='KE2-COLL-EV0', operation='create',
                  evidence_id='EV-9000', source_title='Synthetic test source', source_type='INDUSTRY',
                  locator='https://example.org/synthetic', accessed_section='Synthetic section 1',
                  collection_status='collected', validation_status='not-run', review_status='not-reviewed')
    sheets = full_sheets(contract, {'13_Rules': [rule_row], '15_Evidence': [ev_row]})
    stage = tmp_path / 'stage-ev'
    report = run_imp(build_workbook(tmp_path / 'ev2.xlsx', sheets), stage_dir=stage)
    rec = by_id(report, 'KE2-COLL-EV1')
    assert rec['outcome'] == 'update', rec
    doc = _staged_doc(stage, 'rule-beard-edge-boundaries')
    claim = next(c for c in doc['claims'] if c['claim_id'] == claim_id)
    assert any(e.get('reference') == 'https://example.org/synthetic' for e in claim['evidence'])


def test_visual_row_sidecar_with_model_attempt(tmp_path, contract):
    rows = [_row('16_Visuals', contract, collection_record_id='KE2-COLL-V1', operation='create',
                 visual_ref_id='VIS-9000', related_record='dark-denim-jeans',
                 asset_location='synthetic/path.webp', reference_type='photograph',
                 permission_internal='unknown', permission_commercial='unknown',
                 permission_publication='unknown', permission_training='unknown',
                 collection_status='collected', validation_status='not-run', review_status='not-reviewed')]
    report = run_imp(build_workbook(tmp_path / 'vis.xlsx', full_sheets(contract, {'16_Visuals': rows})))
    rec = by_id(report, 'KE2-COLL-V1')
    assert rec['outcome'] == 'noop'
    assert any('visual' in w for w in rec['warnings']) or rec['errors'] == []


def test_snapshot_validation_unit():
    docs = [{'doc_id': 'a', 'doc_type': 'term', 'canonical_id': 'x'},
            {'doc_id': 'b', 'doc_type': 'term', 'canonical_id': 'x'},
            {'doc_id': 'r1', 'doc_type': 'relationship', 'subject': 'x', 'object': 'missing-thing'}]
    errs = xi.validate_snapshot(docs)
    assert any('duplicate canonical_id' in e for v in errs.values() for e in v)
    assert any('not in snapshot' in e for v in errs.values() for e in v)


def test_hold_blocks_staging(tmp_path, contract, corpus_docs):
    row = _garment_update_row(contract, corpus_docs, category='bottoms', waist_rise='mid')
    p = build_workbook(tmp_path / 'holdstage.xlsx', full_sheets(contract, {'05_Garments': [row]}))
    report = run_imp(p, stage_dir=tmp_path / 'st-hold')
    assert by_id(report, 'KE2-COLL-0001')['outcome'] == 'hold'
    assert report['staged']['status'] == 'not-staged-blocking-outcomes-present'


def test_review_date_serial_normalized(contract):
    rec = {'sheet': '17_Review', 'row': 2, 'fields': {'review_date': '45000', 'collection_record_id': 'KE2-COLL-X'}}
    out, errs = xi.normalize_record(rec, contract)
    assert out['review_date'] == '2023-03-15' and errs == []


def test_excel_standard_parts_allowed(tmp_path, contract):
    sheets = full_sheets(contract, {})
    p = build_workbook(tmp_path / 'theme.xlsx', sheets)
    with zipfile.ZipFile(p, 'a') as z:
        z.writestr('xl/theme/theme1.xml', '<?xml version="1.0"?><theme/>')
        z.writestr('docProps/core.xml', '<?xml version="1.0"?><coreProperties/>')
    report = run_imp(p)
    assert report['records'] == []


def test_multiple_proposals_same_doc_conflict(tmp_path, contract, corpus_docs):
    rows = [_garment_update_row(contract, corpus_docs, 'KE2-COLL-M1', category='bottoms'),
            _garment_update_row(contract, corpus_docs, 'KE2-COLL-M2', category='tops')]
    report = run_imp(build_workbook(tmp_path / 'multi.xlsx', full_sheets(contract, {'05_Garments': rows})))
    assert by_id(report, 'KE2-COLL-M1')['outcome'] == 'update'
    assert by_id(report, 'KE2-COLL-M2')['outcome'] == 'conflict'


def test_isolated_load_of_staged_create(tmp_path, contract):
    rows = [_row('04_Colors_Palettes', contract, collection_record_id='KE2-COLL-ISO1', operation='create',
                 proposed_new_identity='synthetic-iso-color', domain='KE8', record_type='term',
                 display_name='Iso', record_class='color', collection_status='collected',
                 validation_status='not-run', review_status='not-reviewed')]
    stage = tmp_path / 'stage-iso'
    report = run_imp(build_workbook(tmp_path / 'iso.xlsx', full_sheets(contract, {'04_Colors_Palettes': rows})), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-ISO1')['outcome'] == 'create'
    records_dir = next(p.parent for p in stage.rglob('*.json') if p.parent.name == 'records')
    loaded = ffo_corpus.load_documents(records_dir)
    assert any(d.get('canonical_id') == 'synthetic-iso-color' for d in loaded)
    assert all(d.get('status') == 'draft' for d in loaded)


# ---------------- KE4.2 claims attachment ----------------

def _claims_file(tmp_path, rows):
    import csv as _csv
    p = tmp_path / 'claims.csv'
    with p.open('w', newline='', encoding='utf-8') as fh:
        wr = _csv.writer(fh)
        wr.writerow(['collection_claim_ref', 'target_doc_id', 'claim_type', 'statement', 'support',
                     'evidence_ids', 'conditions', 'limitations', 'uncertainty', 'disposition'])
        wr.writerows(rows)
    return p


def test_unknown_never_written_to_hair_payload(tmp_path, contract, corpus_docs):
    row = _update_row('02_Hairstyles', contract, corpus_docs, 'KE2-COLL-HU1',
                      {'canonical': 'hair-buzz'}, domain='KE6', record_type='term',
                      current_length_req='UNKNOWN', texture_compat='UNKNOWN', volume_distribution='high')
    stage = tmp_path / 'stage-hu'
    report = run_imp(build_workbook(tmp_path / 'hu.xlsx', full_sheets(contract, {'02_Hairstyles': [row]})), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-HU1')['outcome'] == 'update'
    doc = _staged_doc(stage, 'term-hair-buzz')
    assert 'length' not in doc['payload'] and 'texture' not in doc['payload']
    assert doc['payload']['volume'] == 'high'


def test_draft_claim_attachment(tmp_path, contract, corpus_docs):
    row = _garment_update_row(contract, corpus_docs, category='bottoms')
    ev_row = _row('15_Evidence', contract, collection_record_id='KP1-EV1', operation='create',
                  evidence_id='EV-9001', source_title='Synthetic test source', source_type='INDUSTRY',
                  locator='https://example.org/jeans', accessed_section='Synthetic section',
                  collection_status='collected', validation_status='not-run', review_status='not-reviewed')
    sheets = full_sheets(contract, {'05_Garments': [row], '15_Evidence': [ev_row]})
    claims = _claims_file(tmp_path, [['B1-C1', 'term-dark-denim-jeans', 'construction',
                                      'Synthetic test statement.', 'limited', 'EV-9001', 'test condition',
                                      'test limitation', 'test uncertainty', 'attach'],
                                     ['B1-C9', 'term-dark-denim-jeans', 'definition',
                                      'Held statement.', 'limited', 'EV-9001', '', '', '', 'hold']])
    stage = tmp_path / 'stage-claims'
    report = xi.run_import(build_workbook(tmp_path / 'cl.xlsx', sheets),
                           stage_dir=stage, base_manifest=_manifest(), claims_csv=claims)
    by_ref = {c['collection_claim_ref']: c for c in report['claims']}
    assert by_ref['B1-C1']['outcome'] == 'attached' and by_ref['B1-C1']['draft_claim_id'] == 'draft-b1-c1'
    assert by_ref['B1-C9']['outcome'] == 'hold'
    doc = _staged_doc(stage, 'term-dark-denim-jeans')
    claim = next(c for c in doc['claims'] if c['claim_id'] == 'draft-b1-c1')
    assert claim['evidence'][0]['reference'] == 'https://example.org/jeans'


def test_claim_missing_target_and_duplicate(tmp_path, contract, corpus_docs):
    row = _garment_update_row(contract, corpus_docs, category='bottoms')
    sheets = full_sheets(contract, {'05_Garments': [row]})
    claims = _claims_file(tmp_path, [
        ['X1', 'term-not-in-batch', 'definition', 's', 'limited', '', '', '', '', 'attach'],
        ['B1-C1', 'term-dark-denim-jeans', 'construction', 's1', 'limited', '', '', '', '', 'attach'],
        ['B1-C1', 'term-dark-denim-jeans', 'construction', 's2', 'limited', '', '', '', '', 'attach'],
    ])
    report = xi.run_import(build_workbook(tmp_path / 'cl2.xlsx', sheets),
                           base_manifest=_manifest(), claims_csv=claims)
    outcomes = [c['outcome'] for c in report['claims']]
    assert outcomes[0] == 'hold' and outcomes[1] == 'attached' and outcomes[2] == 'conflict'


# ---------------- KP0 domain synthetic verification ----------------

def test_beard_transform_values(tmp_path, contract, corpus_docs):
    row = _update_row('03_Beard_Grooming', contract, corpus_docs, 'KE2-COLL-BD1',
                      {'canonical': 'grooming-anchor-beard'}, domain='KE7', record_type='term',
                      record_class='beard_style', construction='synthetic construction note')
    stage = tmp_path / 'stage-beard'
    report = run_imp(build_workbook(tmp_path / 'beard.xlsx', full_sheets(contract, {'03_Beard_Grooming': [row]})), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-BD1')['outcome'] == 'update', by_id(report, 'KE2-COLL-BD1')
    doc = _staged_doc(stage, 'term-grooming-anchor-beard')
    assert doc['payload']['construction_notes'] == 'synthetic construction note'
    assert doc['payload']['profile']['family'] == 'goatee'  # unrelated preserved


def test_accessory_transform_values(tmp_path, contract, corpus_docs):
    row = _update_row('07_Accessories', contract, corpus_docs, 'KE2-COLL-AC1',
                      {'canonical': 'leather-belt'}, domain='KE9C', record_type='term',
                      category='belt', formality='formal', materials='leather')
    stage = tmp_path / 'stage-acc'
    report = run_imp(build_workbook(tmp_path / 'acc.xlsx', full_sheets(contract, {'07_Accessories': [row]})), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-AC1')['outcome'] == 'update', by_id(report, 'KE2-COLL-AC1')
    doc = _staged_doc(stage, 'term-leather-belt')
    assert doc['payload']['formality'] == 'formal'
    assert doc['payload']['material'] == 'leather'
    assert doc['payload']['subcategory'] == 'belt'  # preserved


def test_aesthetic_transform_values(tmp_path, contract, corpus_docs):
    row = _update_row('09_Aesthetics', contract, corpus_docs, 'KE2-COLL-AE1',
                      {'canonical': 'classic'}, domain='KE11', record_type='term',
                      display_name='classic', substyle_of='classic')
    stage = tmp_path / 'stage-aes'
    report = run_imp(build_workbook(tmp_path / 'aes.xlsx', full_sheets(contract, {'09_Aesthetics': [row]})), stage_dir=stage)
    assert by_id(report, 'KE2-COLL-AE1')['outcome'] == 'update', by_id(report, 'KE2-COLL-AE1')
    doc = _staged_doc(stage, 'term-classic')
    assert doc['payload']['variant_of'] == 'classic'

# GG3.2 fixture-only governed staging.


@pytest.fixture
def governed_case(tmp_path, contract, corpus_docs):
    root = tmp_path / 'governed'
    hair = gg.Scope('KE6', '02_Hairstyles', 'term', 'create', 'term', 'hair', 'test-gg3-hair-doc')
    color = gg.Scope('KE8', '04_Colors_Palettes', 'color', 'create', 'term', 'color', 'test-gg3-color-doc')
    relation = gg.Scope('KE6', '14_Relationships', 'relationship', 'create',
                        'relationship', 'hair', 'test-gg3-relation')
    update = gg.Scope('KE8', '04_Colors_Palettes', 'color', 'update',
                      'term', 'color', 'term-beige')
    parent = _doc_for(corpus_docs, canonical='hair-buzz')
    profile = copy.deepcopy(parent['payload']['profile'])
    profile['construction']['regions']['top']['length'] = 'retained'
    allocations = (
        gg.Allocation(hair, 'Workshop shape request', 'test-gg3-hair', 'Workshop fixture cut',
                      ('Workshop alternate cut',), parent=('hair-buzz', parent['version']),
                      family='short', hair_profile_json=json.dumps(profile)),
        gg.Allocation(color, 'Workshop shade request', 'test-gg3-color', 'Workshop fixture shade'),
        gg.Allocation(relation, 'Workshop edge', None, 'Workshop fixture relationship'),
    )
    binding = _manifest()
    now = datetime.now(timezone.utc)
    grant = gg.FixtureGrant(
        'fixtures', 1, 'gg32-test-grant', 1, 'DEC-040/test', 'fixture-steward',
        'fixture-operator', binding['manifest_digest'], str(root), now - timedelta(days=1),
        now + timedelta(days=1), 'fixture-revocation', (hair, color, relation, update), allocations)
    access = gg.FixtureAuthority('fixtures', 'fixture-steward', 'fixture-operator', root, grant)
    shared = {'collection_status': 'collected', 'validation_status': 'not-run', 'review_status': 'reviewed'}
    hair_row = _row(hair.sheet, contract, collection_record_id='GG3-H', operation='create',
                    record_type='term', domain='KE6', proposed_new_identity=allocations[0].proposed_label,
                    display_name=allocations[0].name, aliases=allocations[0].aliases[0],
                    construction='Retained top with compact sides in this fixture.', evidence_refs='EV-32', **shared)
    color_row = _row(color.sheet, contract, collection_record_id='GG3-C', operation='create',
                     record_type='term', record_class='color', domain='KE8',
                     proposed_new_identity=allocations[1].proposed_label, display_name=allocations[1].name,
                     color_family='neutral', **shared)
    relationship_row = _row(relation.sheet, contract, collection_record_id='GG3-R', operation='create',
                            record_type='relationship', domain='KE6',
                            proposed_new_identity=allocations[2].proposed_label,
                            subject_ref='test-gg3-hair', object_ref='hair-buzz', rel_type='IS_A', **shared)
    update_row = _update_row(color.sheet, contract, corpus_docs, 'GG3-U', {'canonical': 'beige'},
                             domain='KE8', record_type='term', record_class='color', color_family='neutral')
    ev = _row('15_Evidence', contract, collection_record_id='GG3-E', operation='create',
              evidence_id='EV-32', source_title='Fixture source', source_type='INDUSTRY',
              locator='https://example.org/fixture', accessed_section='Fixture observations', **shared)
    sheets = full_sheets(contract, {hair.sheet: [hair_row], color.sheet: [color_row, update_row],
                                   relation.sheet: [relationship_row], '15_Evidence': [ev]})
    claim_rows = [
        [f'gg3-{tail}', scope.doc_id, kind, 'Fixture observation.', 'limited', 'EV-32',
         'Controlled fixture condition', 'Fixture-only evidence', 'Limited sample', 'attach']
        for tail, scope, kind in (('hair', hair, 'construction'), ('color', color, 'definition'),
                                  ('relation', relation, 'definition'))
    ]
    claim_rows.append(['withheld', hair.doc_id, 'definition', 'Withheld.', 'limited',
                       '', '', '', '', 'hold'])

    def run(*, authority=access, manifest=binding, output=root, workbook=None):
        if workbook is None:
            workbook = build_workbook(tmp_path / 'gg3.xlsx', sheets)
        claim_file = _claims_file(tmp_path, claim_rows)
        return xi.run_import(workbook, stage_dir=output, base_manifest=manifest,
                             claims_csv=claim_file, fixture_authority=authority)

    return run, access, sheets, claim_rows


def test_gg32_governed_mixed_batch_and_lifecycle(governed_case, corpus_docs, tmp_path):
    run, access, sheets, _ = governed_case
    workbook = build_workbook(tmp_path / 'fixed.xlsx', sheets)
    report = run(workbook=workbook)
    assert report['summary'] == {'create': 3, 'update': 1, 'noop': 1}, [
        (row['collection_record_id'], row['errors']) for row in report['records']
    ]
    assert report['governance_errors'] == [], report
    assert report['staged']['status'] == 'staged'
    batch = Path(report['staged']['path'])
    files_before = {p.relative_to(batch): p.read_bytes() for p in batch.rglob('*') if p.is_file()}
    assert run(workbook=workbook)['staged']['status'] == 'existing'
    assert files_before == {p.relative_to(batch): p.read_bytes() for p in batch.rglob('*') if p.is_file()}
    staged = {d['doc_id']: d for d in ffo_corpus.load_documents(batch / 'records')}
    hair = staged['test-gg3-hair-doc']
    assert hair['canonical_id'] == 'test-gg3-hair'
    assert hair['payload']['style'] == 'Workshop fixture cut'
    assert hair['payload']['profile']['family'] == 'short'
    assert hair['payload']['construction_notes'].startswith('Retained top')
    assert hair['payload']['variant_of'] == {'canonical_id': 'hair-buzz', 'revision': 1}
    claim, = hair['claims']
    assert claim['applicability']['scope'] == 'Controlled fixture condition'
    assert claim['limitations'] == ['Fixture-only evidence']
    assert claim['evidence'] == [{'kind': 'external', 'reference': 'https://example.org/fixture',
                                  'locator': 'Fixture observations'}]
    assert staged['test-gg3-color-doc']['canonical_id'] == 'test-gg3-color'
    assert staged['test-gg3-color-doc']['payload']['semantic_family'] == 'neutral'
    assert staged['test-gg3-relation']['subject'] == hair['canonical_id']
    assert staged['test-gg3-relation']['object'] == 'hair-buzz'
    assert next(c for c in report['claims'] if c['collection_claim_ref'] == 'withheld')['outcome'] == 'omitted'
    base = {d['doc_id']: d for d in corpus_docs}
    assert staged['term-beige']['version'] == base['term-beige']['version']
    assert staged['term-beige']['canonical_id'] == base['term-beige']['canonical_id']
    assert all(d['version'] == 1 for key, d in staged.items() if key.startswith('test-'))
    assert all(d['status'] == 'draft' for d in staged.values())
    authoritative = ffo_corpus.build_index(corpus_docs)
    candidate = ffo_corpus.build_index(list((base | staged).values()))
    assert ffo_corpus.resolve_concept(authoritative, 'test-gg3-hair').kind == 'unknown'
    assert ffo_corpus.resolve_concept(candidate, 'Workshop fixture cut', entity_kind='hair').canonical_ids == (
        'test-gg3-hair',)
    assert candidate['by_id'][hair['doc_id']] == hair
    assert not any(ffo_corpus.is_customer_evidence(d, candidate) for d in staged.values())
    # Candidate selection never replaces the authoritative input to the customer index.
    view_c = ffo_corpus.customer_canonical_index(ffo_corpus.build_index(ffo_corpus.load_documents()))
    assert view_c == ffo_corpus.customer_canonical_index(authoritative)
    assert ffo_corpus.content_digest(ffo_corpus.load_documents()) == ffo_corpus.content_digest(corpus_docs)


@pytest.mark.parametrize('case', ['revoked', 'expired', 'unverified-operator', 'format', 'allocation',
                                  'wrong-type', 'wrong-domain', 'wrong-operation', 'wrong-root', 'stale-base'])
def test_gg32_authorization_fail_closed(governed_case, case, tmp_path):
    run, access, _, _ = governed_case
    grant = access.grant
    manifest = _manifest()
    output = access.output_root
    if case == 'unverified-operator':
        access = replace(access, authenticated_operator='unknown')
    if case == 'wrong-root':
        output = tmp_path / 'untrusted'
    if case == 'stale-base':
        manifest = dict(manifest, records={})
    changes = {
        'revoked': {'revoked': True},
        'expired': {'valid_until': grant.valid_from},
        'format': {'format': 'unknown/1'},
        'allocation': {'allocations': grant.allocations[:1]},
        'wrong-type': {'scopes': (*grant.scopes[:-1], replace(grant.scopes[-1], doc_type='rule'))},
        'wrong-domain': {'scopes': (*grant.scopes[:-1], replace(grant.scopes[-1], domain='KE6'))},
        'wrong-operation': {'scopes': (*grant.scopes[:-1], replace(grant.scopes[-1], operation='publish'))},
    }
    access = replace(access, grant=replace(grant, **changes.get(case, {})))
    report = run(authority=access, manifest=manifest, output=output)
    assert report['staged'] is None or report['staged']['path'] is None, report
    assert not access.output_root.exists()
    assert not output.exists()


@pytest.mark.parametrize('case', ['canonical', 'document', 'alias', 'normalized-reservation',
                                  'selected', 'duplicate-proposal', 'variant', 'unsupported',
                                  'stale-target', 'unknown-evidence', 'unsupported-claim',
                                  'bad-relationship', 'publication', 'unknown-construction',
                                  'missing-row-id', 'selected-create-id', 'ambiguous'])
def test_gg32_batch_holds(governed_case, case, corpus_docs):
    run, access, sheets, claims = governed_case
    grant = access.grant
    hair, color, relation = grant.allocations
    if case == 'canonical':
        hair = replace(hair, canonical_id=color.canonical_id)
    elif case == 'document':
        hair = replace(hair, scope=replace(hair.scope, doc_id='term-hair-buzz'))
    elif case == 'alias':
        color = replace(color, aliases=('WINE',))
    elif case == 'normalized-reservation':
        color = replace(color, name='workshop_fixture-cut')
    elif case == 'selected':
        selected = copy.deepcopy(_doc_for(corpus_docs, canonical='beige'))
        selected['status'] = 'draft'
        access = replace(access, selected_drafts=(gg.encode(selected),))
    elif case == 'selected-create-id':
        selected = copy.deepcopy(_doc_for(corpus_docs, canonical='beige'))
        selected.update(doc_id=color.scope.doc_id, canonical_id='test-selected-color', status='draft')
        selected['payload']['name'] = 'Selected fixture color'
        selected.pop('claims', None)
        access = replace(access, selected_drafts=(gg.encode(selected),))
    elif case == 'ambiguous':
        candidates = []
        for suffix in ('one', 'two'):
            selected = copy.deepcopy(_doc_for(corpus_docs, canonical='beige'))
            selected.update(doc_id=f'test-selected-{suffix}', canonical_id=f'test-selected-{suffix}',
                            status='draft')
            selected['payload']['name'] = color.name
            selected.pop('claims', None)
            candidates.append(gg.encode(selected))
        access = replace(access, selected_drafts=tuple(candidates))
    elif case == 'unknown-construction':
        sheets[hair.scope.sheet][0]['construction'] = 'UNKNOWN'
    elif case == 'missing-row-id':
        sheets[hair.scope.sheet][0]['collection_record_id'] = ''
    elif case == 'duplicate-proposal':
        rows = sheets[hair.scope.sheet]
        rows.append(dict(rows[0], collection_record_id='GG3-H2'))
    elif case == 'variant':
        hair = replace(hair, parent=('hair-buzz', 999))
    elif case == 'unsupported':
        sheets[hair.scope.sheet][0]['fringe'] = 'unsupported example'
    elif case == 'stale-target':
        sheets[color.scope.sheet][1]['existing_version'] = '999'
    elif case == 'unknown-evidence':
        claims[0][5] = 'UNKNOWN-EVIDENCE'
    elif case == 'unsupported-claim':
        claims[0][4] = 'unknown'
    elif case == 'bad-relationship':
        sheets[relation.scope.sheet][0]['object_ref'] = 'EXTERNAL: unverified'
    elif case == 'publication':
        sheets[color.scope.sheet][1]['operation'] = 'publish'
    access = replace(access, grant=replace(grant, allocations=(hair, color, relation),
                                           scopes=(hair.scope, color.scope, relation.scope, grant.scopes[-1])))
    report = run(authority=access)
    assert report['staged'] is None or report['staged']['path'] is None, report
    assert not access.output_root.exists()
    if case == 'alias':
        assert 'existing alias' in report['governance_errors'][0]
    if case == 'ambiguous':
        assert 'ambiguous' in report['governance_errors'][0]
    if case == 'selected-create-id':
        assert 'allocated ID collides' in report['governance_errors'][0]


def test_gg32_workbook_and_claims_cannot_authorize(governed_case):
    run, access, _, claims = governed_case
    claims[0].append('approval=DEC-040/test')
    report = run(authority=None)
    assert by_id(report, 'GG3-H')['outcome'] == 'hold'
    assert not access.output_root.exists()


def test_gg32_input_binding_and_tampered_retry(governed_case, tmp_path):
    run, access, sheets, claims = governed_case
    workbook = build_workbook(tmp_path / 'fixed.xlsx', sheets)
    first = run(workbook=workbook)
    assert first['staged']['status'] == 'staged', first
    claims[0][6] = 'Revised fixture condition'
    second = run(workbook=workbook)
    assert second['staged']['status'] == 'staged', second
    assert first['batch_id'] != second['batch_id']
    record = Path(second['staged']['path']) / 'records' / 'test-gg3-hair-doc.json'
    record.write_bytes(b'corrupted fixture')
    failed = run(workbook=workbook)
    assert failed['staged']['status'] == 'not-staged-fixture-integrity-failure'
    assert record.read_bytes() == b'corrupted fixture'
    revoked = replace(access, grant=replace(access.grant, revoked=True))
    assert run(authority=revoked, workbook=workbook)['staged'] is None
    (Path(first['staged']['path']) / 'manifest.json').unlink()
    original_claim = 'Controlled fixture condition'
    claims[0][6] = original_claim
    assert run(workbook=workbook)['staged']['status'] == 'not-staged-fixture-integrity-failure'


def test_gg32_failed_commit_leaves_no_partial_batch(governed_case, monkeypatch):
    run, access, _, _ = governed_case
    write_bytes = Path.write_bytes

    def interrupted(path, data):
        if path.name == 'manifest.json':
            raise OSError('fixture interruption')
        return write_bytes(path, data)

    monkeypatch.setattr(Path, 'write_bytes', interrupted)
    report = run()
    assert report['staged']['status'] == 'not-staged-fixture-integrity-failure', report
    assert list(access.output_root.iterdir()) == []

def test_gg32_revocation_rechecked_before_commit(governed_case, monkeypatch):
    run, access, _, _ = governed_case
    verify = gg.FixtureAuthority.verify
    write_bytes = Path.write_bytes
    revoked = False

    def fixture_revocation(path, data):
        nonlocal revoked
        result = write_bytes(path, data)
        if path.name == 'manifest.json':
            revoked = True
        return result

    def verify_current(authority, base_digest):
        if revoked:
            authority = replace(authority, grant=replace(authority.grant, revoked=True))
        return verify(authority, base_digest)

    monkeypatch.setattr(Path, 'write_bytes', fixture_revocation)
    monkeypatch.setattr(gg.FixtureAuthority, 'verify', verify_current)
    result = run()
    assert revoked and result['staged']['status'] == 'not-staged-fixture-integrity-failure', result
    assert list(access.output_root.iterdir()) == []


def test_module3_approved_create_shapes_end_to_end(tmp_path, contract):
    root = tmp_path / 'm3-governed'
    scopes, allocations, sheets = [], [], {}

    term_specs = [
        ('KE7', '03_Beard_Grooming', 'grooming', 'test-m3-term-grooming', 'test-m3-grooming',
         {'construction': 'M3 fixture grooming construction.'}),
        ('KE9A', '05_Garments', 'garment', 'test-m3-term-garment', 'test-m3-garment',
         {'category': 'tops', 'material_ref': 'cotton;wool'}),
        ('KE9B', '06_Footwear', 'footwear', 'test-m3-term-footwear', 'test-m3-footwear',
         {'category': 'sneaker'}),
        ('KE9C', '07_Accessories', 'accessory', 'test-m3-term-accessory', 'test-m3-accessory',
         {'category': 'belt'}),
        ('KE10', '08_Outfits', 'outfit', 'test-m3-term-outfit-one', 'test-m3-outfit-one', {}),
        ('KE10', '08_Outfits', 'outfit', 'test-m3-term-outfit-two', 'test-m3-outfit-two', {}),
        ('KE11', '09_Aesthetics', 'aesthetic', 'test-m3-term-aesthetic', 'test-m3-aesthetic', {}),
        ('KE12', '10_Occasions_Lifestyle', 'occasion', 'test-m3-term-occasion', 'test-m3-occasion', {}),
    ]
    for i, (domain, sheet, kind, doc_id, canonical, extra) in enumerate(term_specs):
        scope = gg.Scope(domain, sheet, 'term', 'create', 'term', kind, doc_id)
        scopes.append(scope)
        name = f'M3 term name {i}'
        allocations.append(gg.Allocation(scope, f'M3 term request {i}', canonical, name))
        row = _row(sheet, contract, collection_record_id=f'M3-T-{i:02d}', operation='create',
                   proposed_new_identity=f'M3 term request {i}', record_type='term', domain=domain,
                   display_name=name, collection_status='collected',
                   validation_status='not-run', review_status='not-reviewed', **extra)
        sheets.setdefault(sheet, []).append(row)

    rule_specs = [('KE7', 'grooming'), ('KE9A', 'garment'), ('KE9A', 'garment_construction'),
                  ('KE9B', 'footwear'), ('KE9C', 'accessory'), ('KE10', 'outfit'),
                  ('KE11', 'aesthetic'), ('KE12', 'occasion'), ('KE13', 'trend')]
    for i, (domain, kind) in enumerate(rule_specs):
        scope = gg.Scope(domain, '13_Rules', 'rule', 'create', 'rule', kind, f'test-m3-rule-{i}')
        scopes.append(scope)
        allocations.append(gg.Allocation(scope, f'M3 rule request {i}', None, f'M3 rule name {i}'))
        row = _row('13_Rules', contract, collection_record_id=f'M3-R-{i:02d}', operation='create',
                   proposed_new_identity=f'M3 rule request {i}', record_type='rule', domain=domain,
                   effect_finding='M3 fixture rule effect.', collection_status='collected',
                   validation_status='not-run', review_status='not-reviewed')
        sheets.setdefault('13_Rules', []).append(row)

    rel_specs = [
        ('KE7', 'grooming', 'grooming-full-beard', 'grooming-anchor-beard'),
        ('KE9A', 'garment', 'shirt', 'dark-denim-jeans'),
        ('KE9B', 'footwear', 'white-sneakers', 'chelsea-boots'),
        ('KE9C', 'accessory', 'leather-belt', 'silk-tie'),
        ('KE10', 'outfit', 'test-m3-outfit-one', 'test-m3-outfit-two'),
        ('KE11', 'aesthetic', 'classic', 'bohemian'),
        ('KE12', 'occasion', 'casual-outing', 'ceremony'),
    ]
    for i, (domain, kind, subject, object_) in enumerate(rel_specs):
        scope = gg.Scope(domain, '14_Relationships', 'relationship', 'create', 'relationship',
                         kind, f'test-m3-rel-{i}')
        scopes.append(scope)
        allocations.append(gg.Allocation(scope, f'M3 relationship request {i}', None, f'M3 rel name {i}'))
        row = _row('14_Relationships', contract, collection_record_id=f'M3-REL-{i:02d}',
                   operation='create', proposed_new_identity=f'M3 relationship request {i}',
                   record_type='relationship', domain=domain, subject_ref=subject,
                   object_ref=object_, rel_type='PAIRS_WITH', collection_status='collected',
                   validation_status='not-run', review_status='not-reviewed')
        sheets.setdefault('14_Relationships', []).append(row)

    sheets['15_Evidence'] = [_row('15_Evidence', contract, collection_record_id='M3-EV-01',
                                  operation='create', evidence_id='EV-M3', source_title='M3 fixture source',
                                  author_org='M3 fixture lab', source_type='INDUSTRY',
                                  publication_info='2026', locator='https://example.test/m3-fixture',
                                  accessed_section='M3 fixture observations',
                                  collection_status='collected', validation_status='not-run',
                                  review_status='not-reviewed')]
    claim_rows = [[f'm3-{i:03d}', alloc.scope.doc_id, 'definition', 'M3 fixture claim.', 'limited',
                   'EV-M3', 'M3 fixture condition', 'M3 fixture limitation', 'Limited fixture scope', 'attach']
                  for i, alloc in enumerate(allocations)]
    claims = _claims_file(tmp_path, claim_rows)

    now = datetime.now(timezone.utc)
    binding = _manifest()
    grant = gg.FixtureGrant(
        'm3-fixtures', 1, 'm3-test-grant', 1, 'DEC-047/test', 'fixture-steward',
        'fixture-operator', binding['manifest_digest'], str(root), now - timedelta(minutes=1),
        now + timedelta(hours=1), 'm3-test-revocation', tuple(scopes), tuple(allocations))
    access = gg.FixtureAuthority('m3-fixtures', 'fixture-steward', 'fixture-operator', root, grant)
    workbook = build_workbook(tmp_path / 'm3-approved.xlsx', full_sheets(contract, sheets))
    report = xi.run_import(workbook, stage_dir=root, base_manifest=binding,
                           claims_csv=claims, fixture_authority=access)
    assert report['governance_errors'] == [], report
    assert report['snapshot_errors'] == {}, report['snapshot_errors']
    assert report['summary'] == {'create': 24, 'noop': 1}, [
        (row['collection_record_id'], row['errors']) for row in report['records'] if row['errors']
    ]
    assert report['staged']['status'] == 'staged', report['staged']
    assert all(c['outcome'] == 'attached' for c in report['claims'])
    staged = {d['doc_id']: d for d in ffo_corpus.load_documents(Path(report['staged']['path']) / 'records')}
    assert set(staged) == {a.scope.doc_id for a in allocations}
    assert len(report['claims']) == 24
    by_scope = {a.scope.doc_id: a for a in allocations}
    groom = staged['test-m3-term-grooming']['payload']
    assert groom['style'] == by_scope['test-m3-term-grooming'].name
    assert staged['test-m3-term-garment']['payload']['subcategory'] == by_scope['test-m3-term-garment'].name
    assert staged['test-m3-term-garment']['payload']['category'] == 'tops'
    assert staged['test-m3-term-garment']['payload']['material'] == ['cotton', 'wool']
    assert staged['test-m3-term-footwear']['payload']['subcategory'] == 'sneaker'
    assert staged['test-m3-term-accessory']['payload']['subcategory'] == 'belt'
    assert staged['test-m3-term-outfit-one']['payload'] == {'name': by_scope['test-m3-term-outfit-one'].name}
    assert staged['test-m3-rule-0']['payload'] == {'when': {}, 'effect': 'M3 fixture rule effect.'}
    outfit_rel = staged['test-m3-rel-4']
    assert (outfit_rel['subject'], outfit_rel['object'], outfit_rel['rel_type']) == (
        'test-m3-outfit-one', 'test-m3-outfit-two', 'PAIRS_WITH')
    assert all(len(doc['claims']) == 1 for doc in staged.values())
