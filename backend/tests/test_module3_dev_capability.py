"""Module 3 development-capability regression tests (KE7-KE13).

These tests use the existing GG3.2 fixture authority, the existing corpus
index, and the development overlay. Generated bulk documents are fixtures:
they are never counted as fashion knowledge and never enter `dev_knowledge/`.
"""

from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

import pytest

from app.data.ffo import corpus as ffo_corpus
from app.data.ffo import excel_import as xi
from app.data.ffo import staging_governance as gg

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import dev_knowledge as dk  # noqa: E402


@pytest.fixture(scope='module')
def docs():
    return ffo_corpus.load_documents()


@pytest.fixture(scope='module')
def index(docs):
    return xi.CorpusIndex(docs)


@pytest.fixture(scope='module')
def contract():
    return xi.load_contract()


def _grant(scopes, allocations=(), root='unused-root'):
    now = datetime.now(timezone.utc)
    return gg.FixtureGrant(
        'module3-dev', 1, 'module3-dev-grant', 1, 'DEC-045/test', 'dev-steward',
        'dev-operator', dk.BASE_DIGEST, root, now - timedelta(minutes=1),
        now + timedelta(hours=1), 'module3-dev-revocation', tuple(scopes), tuple(allocations))


def _update_fields(domain, sheet, existing, **extra):
    return {'domain': domain, 'operation': 'update', 'existing_canonical_id': existing,
            'record_type': 'term', 'collection_record_id': 'M3-DEV-1', **extra}


def _scope(domain, sheet, kind, doc_id, record_class='term', doc_type='term'):
    return gg.Scope(domain, sheet, record_class, 'update', doc_type, kind, doc_id)


DEC053_CREATE_SHAPES = (
    ('KE5', '01_Face', 'term', 'term', 'face'),
    ('KE7', '03_Beard_Grooming', 'term', 'term', 'grooming'),
    ('KE9A', '05_Garments', 'term', 'term', 'garment'),
    ('KE9B', '06_Footwear', 'term', 'term', 'footwear'),
    ('KE9C', '07_Accessories', 'term', 'term', 'accessory'),
    ('KE10', '08_Outfits', 'term', 'term', 'outfit'),
    ('KE11', '09_Aesthetics', 'term', 'term', 'aesthetic'),
    ('KE12', '10_Occasions_Lifestyle', 'term', 'term', 'occasion'),
    ('KE5', '13_Rules', 'rule', 'rule', 'face'),
    ('KE7', '13_Rules', 'rule', 'rule', 'grooming'),
    ('KE9A', '13_Rules', 'rule', 'rule', 'garment'),
    ('KE9A', '13_Rules', 'rule', 'rule', 'garment_construction'),
    ('KE9B', '13_Rules', 'rule', 'rule', 'footwear'),
    ('KE9C', '13_Rules', 'rule', 'rule', 'accessory'),
    ('KE10', '13_Rules', 'rule', 'rule', 'outfit'),
    ('KE11', '13_Rules', 'rule', 'rule', 'aesthetic'),
    ('KE12', '13_Rules', 'rule', 'rule', 'occasion'),
    ('KE13', '13_Rules', 'rule', 'rule', 'trend'),
    ('KE7', '14_Relationships', 'relationship', 'relationship', 'grooming'),
    ('KE9A', '14_Relationships', 'relationship', 'relationship', 'garment'),
    ('KE9B', '14_Relationships', 'relationship', 'relationship', 'footwear'),
    ('KE9C', '14_Relationships', 'relationship', 'relationship', 'accessory'),
    ('KE10', '14_Relationships', 'relationship', 'relationship', 'outfit'),
    ('KE11', '14_Relationships', 'relationship', 'relationship', 'aesthetic'),
    ('KE12', '14_Relationships', 'relationship', 'relationship', 'occasion'),
)


def _dec053_grant(root, scopes, allocations, *, format='gg3-dev-knowledge-grant/1'):
    now = datetime.now(timezone.utc)
    return gg.FixtureGrant(
        'KE9A-DEV', 1, 'dec053-dev-grant', 1, 'DEC-053/test', 'dev-steward', 'dev-operator',
        dk.BASE_DIGEST, str(root), now - timedelta(minutes=1), now + timedelta(hours=1),
        'dec053-dev-revocation', tuple(scopes), tuple(allocations), format=format)


def _real_create(shape):
    domain, sheet, record_class, doc_type, kind = shape
    if doc_type == 'term':
        doc_id = f'term-dev-{domain.lower()}-{kind}'
        canonical = f'{kind}-dev-{domain.lower()}'
    elif doc_type == 'rule':
        doc_id = f'rule-dev-{domain.lower()}-{kind}'
        canonical = None
    else:
        doc_id = f'rel-dev-{domain.lower()}-{kind}'
        canonical = None
    scope = gg.Scope(domain, sheet, record_class, 'create', doc_type, kind, doc_id)
    allocation = gg.Allocation(scope, f'DEC-053 dev {doc_id}', canonical, f'DEC-053 {doc_id}')
    return scope, allocation


def _development_authority(root, *shapes, format='gg3-dev-knowledge-grant/1'):
    pairs = [_real_create(shape) for shape in shapes]
    grant = _dec053_grant(root, [scope for scope, _ in pairs], [alloc for _, alloc in pairs], format=format)
    return grant, gg.DevelopmentKnowledgeAuthority(
        'KE9A-DEV', 'dev-steward', 'dev-operator', root, grant, (), 'dec053-binding')


@pytest.mark.parametrize(('domain', 'sheet', 'existing', 'doc_id', 'kind'), [
    ('KE7', '03_Beard_Grooming', 'grooming-full-beard', 'term-grooming-full-beard', 'grooming'),
    ('KE9A', '05_Garments', 'shirt', 'term-shirt', 'garment'),
    ('KE9A', '05_Garments', 'yoke', 'term-yoke', 'garment_construction'),
    ('KE9C', '07_Accessories', 'leather-belt', 'term-leather-belt', 'accessory'),
    ('KE11', '09_Aesthetics', 'classic', 'term-classic', 'aesthetic'),
    ('KE12', '10_Occasions_Lifestyle', 'casual-outing',
     'term-occasion-casual-outing', 'occasion'),
])
def test_domain_update_kinds_supported(index, domain, sheet, existing, doc_id, kind):
    """Each remaining domain maps its real entity kinds to its own workbook sheet."""
    scope = _scope(domain, sheet, kind, doc_id)
    grant = _grant([scope])
    rec = {'sheet': sheet}
    fields = _update_fields(domain, sheet, existing)
    assert xi._fixture_operation(grant, rec, fields, {}, index, {}) is None


@pytest.mark.parametrize(('domain', 'sheet', 'existing', 'doc_id', 'kind'), [
    ('KE9A', '05_Garments', 'beige', 'term-beige', 'color'),
    ('KE11', '09_Aesthetics', 'shirt', 'term-shirt', 'garment'),
    ('KE7', '05_Garments', 'grooming-full-beard', 'term-grooming-full-beard', 'grooming'),
])
def test_domain_entity_kind_mismatch_rejected(index, domain, sheet, existing, doc_id, kind):
    """A real document outside the domain's entity kinds stays denied."""
    grant = _grant([_scope(domain, sheet, kind, doc_id)])
    with pytest.raises(gg.GovernanceError):
        xi._fixture_operation(grant, {'sheet': sheet},
                              _update_fields(domain, sheet, existing), {}, index, {})


@pytest.mark.parametrize(('domain', 'doc_id', 'kind'), [
    ('KE7', 'rule-grooming-beard-construction', 'grooming'),
    ('KE9A', 'rule-garment-identity-and-taxonomy', 'garment'),
    ('KE9A', 'rule-construction-and-anatomy', 'garment_construction'),
    ('KE9B', 'rule-k11-footwear', 'footwear'),
    ('KE9C', 'rule-k11-accessories', 'accessory'),
    ('KE10', 'rule-k11-outfit-fundamentals', 'outfit'),
    ('KE11', 'rule-k12-style-aesthetic-fundamentals', 'aesthetic'),
    ('KE12', 'rule-k13-occasion-context-fundamentals', 'occasion'),
    ('KE13', 'rule-k14-trend-fundamentals', 'trend'),
])
def test_domain_rule_updates_supported(index, domain, doc_id, kind):
    """Existing domain rules are updatable through the shared rule sheet."""
    grant = _grant([_scope(domain, '13_Rules', kind, doc_id, record_class='rule', doc_type='rule')])
    fields = {'domain': domain, 'operation': 'update', 'existing_canonical_id': doc_id,
              'record_type': 'rule', 'collection_record_id': 'M3-DEV-RULE'}
    assert xi._fixture_operation(grant, {'sheet': '13_Rules'}, fields, {}, index, {}) is None


def test_identity_edits_stay_denied(index):
    grant = _grant([_scope('KE9A', '05_Garments', 'garment', 'term-shirt')])
    for extra in ({'aliases': 'tee'}, {'variant_of': 'term-top'}, {'proposed_new_identity': 'x'}):
        with pytest.raises(gg.GovernanceError):
            xi._fixture_operation(grant, {'sheet': '05_Garments'},
                                  _update_fields('KE9A', '05_Garments', 'shirt', **extra),
                                  {}, index, {})


APPROVED_CREATE_SHAPES = {
    ('KE5', '01_Face', 'term', 'face'),
    ('KE7', '03_Beard_Grooming', 'term', 'grooming'),
    ('KE9A', '05_Garments', 'term', 'garment'),
    ('KE9B', '06_Footwear', 'term', 'footwear'),
    ('KE9C', '07_Accessories', 'term', 'accessory'),
    ('KE10', '08_Outfits', 'term', 'outfit'),
    ('KE11', '09_Aesthetics', 'term', 'aesthetic'),
    ('KE12', '10_Occasions_Lifestyle', 'term', 'occasion'),
    ('KE5', '13_Rules', 'rule', 'face'),
    ('KE7', '13_Rules', 'rule', 'grooming'),
    ('KE9A', '13_Rules', 'rule', 'garment'),
    ('KE9A', '13_Rules', 'rule', 'garment_construction'),
    ('KE9B', '13_Rules', 'rule', 'footwear'),
    ('KE9C', '13_Rules', 'rule', 'accessory'),
    ('KE10', '13_Rules', 'rule', 'outfit'),
    ('KE11', '13_Rules', 'rule', 'aesthetic'),
    ('KE12', '13_Rules', 'rule', 'occasion'),
    ('KE13', '13_Rules', 'rule', 'trend'),
    ('KE7', '14_Relationships', 'relationship', 'grooming'),
    ('KE9A', '14_Relationships', 'relationship', 'garment'),
    ('KE9B', '14_Relationships', 'relationship', 'footwear'),
    ('KE9C', '14_Relationships', 'relationship', 'accessory'),
    ('KE10', '14_Relationships', 'relationship', 'outfit'),
    ('KE11', '14_Relationships', 'relationship', 'aesthetic'),
    ('KE12', '14_Relationships', 'relationship', 'occasion'),
}
OPERATIONAL_SOURCE_SHAPES = {
    ('KE6', '02_Hairstyles', 'term', 'hair'),
    ('KE8', '04_Colors_Palettes', 'term', 'color'),
    ('KE6', '14_Relationships', 'relationship', 'hair'),
    ('KE8', '14_Relationships', 'relationship', 'color'),
    ('KE6', '13_Rules', 'rule', 'hair'),
    ('KE6', '12_Principles', 'principle', 'hair'),
}


def test_approved_create_shapes_exact_and_operational_frozen():
    assert gg.CREATE_SHAPES == OPERATIONAL_SOURCE_SHAPES | APPROVED_CREATE_SHAPES
    assert gg._OPERATIONAL_SOURCE_SHAPES == OPERATIONAL_SOURCE_SHAPES
    assert gg.OPERATIONAL_CREATE_SHAPES == frozenset({
        ('KE6', '02_Hairstyles', 'term', 'create', 'term', 'hair'),
        ('KE8', '04_Colors_Palettes', 'color', 'create', 'term', 'color'),
        ('KE6', '14_Relationships', 'relationship', 'create', 'relationship', 'hair'),
        ('KE8', '14_Relationships', 'relationship', 'create', 'relationship', 'color'),
        ('KE6', '13_Rules', 'rule', 'create', 'rule', 'hair'),
        ('KE6', '12_Principles', 'principle', 'create', 'principle', 'hair'),
    })


def test_all_approved_shapes_prepare_with_fixture_allocations(tmp_path, docs):
    scopes, allocations = [], []
    for i, (domain, sheet, doc_type, kind) in enumerate(sorted(APPROVED_CREATE_SHAPES)):
        record_class = 'term' if doc_type == 'term' else doc_type
        scope = gg.Scope(domain, sheet, record_class, 'create', doc_type, kind,
                         f'test-m3-{doc_type}-{i}')
        canonical = f'test-m3c-{i}' if doc_type == 'term' else None
        scopes.append(scope)
        allocations.append(gg.Allocation(scope, f'M3 shape {i}', canonical, f'M3 shape name {i}'))
    root = tmp_path / 'm3-prepare'
    root.mkdir()
    grant = _grant(scopes, allocations, str(root))
    authority = gg.FixtureAuthority('module3-dev', 'dev-steward', 'dev-operator', root, grant)
    prepared, _, _ = gg.prepare(authority, docs, dk.BASE_DIGEST)
    assert set(prepared) == {(s.domain, s.sheet, a.proposed_label)
                             for s, a in zip(scopes, allocations)}
    assert len(prepared) == len(APPROVED_CREATE_SHAPES)


TERM_CREATE_FIELDS = {
    'grooming': {'construction': 'M3 fixture grooming construction.'},
    'garment': {'category': 'tops'},
    'footwear': {'category': 'sneaker'},
    'accessory': {'category': 'belt'},
    'outfit': {},
    'aesthetic': {},
    'occasion': {},
}


@pytest.mark.parametrize(('domain', 'sheet', 'kind'), [
    ('KE7', '03_Beard_Grooming', 'grooming'),
    ('KE9A', '05_Garments', 'garment'),
    ('KE9B', '06_Footwear', 'footwear'),
    ('KE9C', '07_Accessories', 'accessory'),
    ('KE10', '08_Outfits', 'outfit'),
    ('KE11', '09_Aesthetics', 'aesthetic'),
    ('KE12', '10_Occasions_Lifestyle', 'occasion'),
])
def test_term_create_payloads_are_schema_valid(index, contract, domain, sheet, kind):
    scope = gg.Scope(domain, sheet, 'term', 'create', 'term', kind, f'test-m3-{kind}-doc')
    allocation = gg.Allocation(scope, f'M3 term {kind}', f'test-m3-{kind}', f'M3 term name {kind}')
    grant = _grant([scope], [allocation])
    fields = {'domain': domain, 'operation': 'create', 'record_type': 'term',
              'record_class': 'term', 'proposed_new_identity': allocation.proposed_label,
              'display_name': allocation.name, 'collection_record_id': f'M3-TERM-{kind}',
              **TERM_CREATE_FIELDS[kind]}
    planned = xi.plan_record({'sheet': sheet, 'row': 1}, fields, index, contract, set(),
                             allocation=xi._fixture_operation(
                                 grant, {'sheet': sheet}, fields,
                                 {(domain, sheet, allocation.proposed_label): allocation}, index, {}))
    assert planned['outcome'] == 'create', planned['errors']
    assert planned['proposal']['entity_kind'] == kind
    assert ffo_corpus.validate_document(planned['proposal']) == []


@pytest.mark.parametrize(('target', 'domain', 'kind'), [
    ('rel-belt-complements-trousers', 'KE9A', 'garment'),
    ('rel-belt-complements-trousers', 'KE9C', 'accessory'),
    ('rel-color-beige-alternative-cream', 'KE8', 'color'),
])
def test_relationship_updates_resolve_domain_from_endpoints(index, target, domain, kind):
    grant = _grant([_scope(domain, '14_Relationships', kind, target,
                           record_class='relationship', doc_type='relationship')])
    fields = {'domain': domain, 'operation': 'update', 'existing_canonical_id': target,
              'record_type': 'relationship', 'collection_record_id': 'M3-REL-UPD'}
    assert xi._fixture_operation(grant, {'sheet': '14_Relationships'}, fields, {}, index, {}) is None


@pytest.mark.parametrize(('target', 'domain', 'kind'), [
    ('rel-belt-complements-trousers', 'KE11', 'aesthetic'),
    ('rel-color-beige-alternative-cream', 'KE9A', 'garment'),
    ('rel-denim-made-from-cotton', 'KE9A', 'garment'),
])
def test_relationship_updates_reject_unresolved_domain(index, target, domain, kind):
    grant = _grant([_scope(domain, '14_Relationships', kind, target,
                           record_class='relationship', doc_type='relationship')])
    fields = {'domain': domain, 'operation': 'update', 'existing_canonical_id': target,
              'record_type': 'relationship', 'collection_record_id': 'M3-REL-DENY'}
    with pytest.raises(gg.GovernanceError):
        xi._fixture_operation(grant, {'sheet': '14_Relationships'}, fields, {}, index, {})


def _color(i, prefix='bulk'):
    return {'doc_id': f'{prefix}-term-{i:05d}', 'doc_type': 'term', 'entity_kind': 'color',
            'canonical_id': f'{prefix}-color-{i:05d}', 'language': 'en',
            'payload': {'name': f'{prefix} color {i}', 'semantic_family': 'test-fixture'},
            'provenance': {'source': 'generated test fixture', 'source_type': 'INFERRED', 'confidence': 0.5},
            'status': 'draft', 'version': 1}


def _relationship(i, prefix='bulk'):
    return {'doc_id': f'{prefix}-rel-{i:05d}', 'doc_type': 'relationship',
            'subject': f'{prefix}-color-{i - 1:05d}', 'object': f'{prefix}-color-{i:05d}',
            'rel_type': 'PAIRS_WITH', 'language': 'en',
            'provenance': {'source': 'generated test fixture', 'source_type': 'INFERRED', 'confidence': 0.5},
            'status': 'draft', 'version': 1}


@pytest.mark.parametrize('count', [100, 1000])
def test_bulk_validation_scales(count):
    """100/1000 generated fixture records index cleanly; abuse still fails closed."""
    generated = [_color(i) for i in range(count)]
    generated += [_relationship(i) for i in range(1, count, 10)]
    started = time.perf_counter()
    built = ffo_corpus.build_index(generated)
    elapsed = time.perf_counter() - started
    assert len(built['by_id']) == len(generated)
    assert len(built['by_canonical']) == count
    assert len(built['relationships']) == len(range(1, count, 10))
    assert elapsed < 30, f'{count} fixture records took {elapsed:.1f}s'

    with pytest.raises(ffo_corpus.CorpusError, match='duplicate doc_id'):
        ffo_corpus.build_index(generated + [_color(0)])

    broken_dep = copy.deepcopy(_color(count))
    broken_dep['claims'] = [{
        'claim_id': 'fixture-claim', 'claim_type': 'definition', 'statement': 'fixture',
        'support': 'limited', 'applicability': {'scope': 'fixture'},
        'evidence': [{'kind': 'local', 'doc_id': 'fixture-missing-doc'}]}]
    with pytest.raises(ffo_corpus.CorpusError, match='unknown local document'):
        ffo_corpus.build_index(generated + [broken_dep])

    invalid = copy.deepcopy(_color(count + 1))
    invalid['payload'] = {}
    with pytest.raises(ffo_corpus.CorpusError):
        ffo_corpus.build_index(generated + [invalid])


def _seal_batch(root: Path, docs, base_digest: str, nonce: str = '') -> str:
    batch_id = sha256(json.dumps([d['doc_id'] for d in docs] + [nonce]).encode()).hexdigest()
    batch = root / 'batches' / batch_id
    records = batch / 'records'
    records.mkdir(parents=True)
    files = {}
    for doc in docs:
        raw = json.dumps(doc, sort_keys=True).encode()
        (records / f"{doc['doc_id']}.json").write_bytes(raw)
        files[f"records/{doc['doc_id']}.json"] = sha256(raw).hexdigest()
    report = {'base_binding': {'manifest_digest': base_digest}, 'summary': {'update': len(docs)}}
    (batch / 'report.json').write_bytes(json.dumps(report).encode())
    files['report.json'] = sha256((batch / 'report.json').read_bytes()).hexdigest()
    manifest = {'format': 'gg3.2-fixture-commit/1', 'plan_id': batch_id, 'files': files}
    (batch / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    registry_path = root / 'registry.json'
    registry = json.loads(registry_path.read_text()) if registry_path.exists() else {
        'format': dk.OVERLAY_FORMAT, 'base_manifest_digest': dk.BASE_DIGEST, 'batches': []}
    registry['batches'].append({'batch_id': batch_id, 'records': len(docs)})
    registry_path.write_text(json.dumps(registry), encoding='utf-8')
    return batch_id


def _overlay_doc(i=1, prefix='overlay'):
    return _color(i, prefix)


def test_overlay_duplicate_id_rejected(tmp_path):
    root = tmp_path / 'overlay-duplicate'
    root.mkdir()
    doc = _overlay_doc()
    _seal_batch(root, [doc], dk.BASE_DIGEST)
    _seal_batch(root, [copy.deepcopy(doc)], dk.BASE_DIGEST, nonce='duplicate')
    with pytest.raises(SystemExit, match='more than one overlay batch'):
        dk.merged(root)


def test_overlay_invalid_dependency_rejected(tmp_path):
    root = tmp_path / 'overlay-dependency'
    root.mkdir()
    broken = _color(1)
    broken['claims'] = [{
        'claim_id': 'overlay-claim', 'claim_type': 'definition', 'statement': 'fixture',
        'support': 'limited', 'applicability': {'scope': 'fixture'},
        'evidence': [{'kind': 'local', 'doc_id': 'overlay-missing-doc'}]}]
    _seal_batch(root, [broken], dk.BASE_DIGEST)
    with pytest.raises(ffo_corpus.CorpusError, match='unknown local document'):
        dk.merged(root)


def test_development_isolation(tmp_path, monkeypatch, docs, index):
    """Overlay identities stay out of the customer projection; production is disabled."""
    base_ids = {d['doc_id'] for d in docs}
    dev = [_overlay_doc()]
    merged_docs = docs + dev
    merged_index = ffo_corpus.build_index(merged_docs)
    dk.customer_boundary(tmp_path, docs, dev, merged_index, base_ids)
    customer = ffo_corpus.customer_canonical_index(ffo_corpus.build_index(docs))
    assert 'overlay-color-00001' not in {c for _, c in customer['by_canonical']}

    monkeypatch.setenv('FANSIVIBE_ENV', 'production')
    with pytest.raises(SystemExit, match='disabled in production'):
        dk.dev_environment()


def test_development_create_shapes_exact_dec053():
    expected = frozenset(
        (domain, sheet, record_class, 'create', doc_type, kind)
        for domain, sheet, record_class, doc_type, kind in DEC053_CREATE_SHAPES)
    assert gg.DEVELOPMENT_CREATE_SHAPES == expected


@pytest.mark.parametrize('shape', DEC053_CREATE_SHAPES)
def test_development_real_identities_allowed_for_dec053_create_shapes(tmp_path, docs, shape):
    root = tmp_path / 'dev'
    root.mkdir()
    root = root.resolve()
    _, authority = _development_authority(root, shape)
    allocations, _, _ = gg.prepare(authority, docs, dk.BASE_DIGEST)
    assert len(allocations) == 1


@pytest.mark.parametrize('shape', DEC053_CREATE_SHAPES)
def test_protected_operational_authority_rejects_dec053_real_creates(tmp_path, docs, shape):
    root = tmp_path / 'dev'
    root.mkdir()
    root = root.resolve()
    grant, _ = _development_authority(root, shape, format='gg3-o2-update-grant/1')
    authority = gg.OperationalUpdateAuthority(
        'KE9A-DEV', 'dev-steward', 'dev-operator', root, grant, (), 'dec053-binding')
    with pytest.raises(gg.GovernanceError, match='operational create authority requires exact supported allocations'):
        gg.prepare(authority, docs, dk.BASE_DIGEST)


def test_development_authority_rejects_unapproved_and_fixture_creates(tmp_path):
    root = tmp_path / 'dev'
    root.mkdir()
    root = root.resolve()
    _, authority = _development_authority(root, ('KE13', '11_Trends', 'term', 'term', 'trend'))
    with pytest.raises(gg.GovernanceError, match='development create authority requires exact supported allocations'):
        authority.verify(dk.BASE_DIGEST)

    scope = gg.Scope('KE9A', '05_Garments', 'term', 'create', 'term', 'garment', 'test-garment-polo')
    allocation = gg.Allocation(scope, 'DEC-053 fixture label', 'test-garment-polo-dev', 'DEC-053 fixture label')
    grant = _dec053_grant(root, [scope], [allocation])
    authority = gg.DevelopmentKnowledgeAuthority(
        'KE9A-DEV', 'dev-steward', 'dev-operator', root, grant, (), 'dec053-binding')
    with pytest.raises(gg.GovernanceError, match='development create authority requires exact supported allocations'):
        authority.verify(dk.BASE_DIGEST)
