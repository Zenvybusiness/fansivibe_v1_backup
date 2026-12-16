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


def _grant(scopes):
    now = datetime.now(timezone.utc)
    return gg.FixtureGrant(
        'module3-dev', 1, 'module3-dev-grant', 1, 'DEC-045/test', 'dev-steward',
        'dev-operator', dk.BASE_DIGEST, 'unused-root', now - timedelta(minutes=1),
        now + timedelta(hours=1), 'module3-dev-revocation', tuple(scopes), ())


def _update_fields(domain, sheet, existing, **extra):
    return {'domain': domain, 'operation': 'update', 'existing_canonical_id': existing,
            'record_type': 'term', 'collection_record_id': 'M3-DEV-1', **extra}


def _scope(domain, sheet, kind, doc_id, record_class='term', doc_type='term'):
    return gg.Scope(domain, sheet, record_class, 'update', doc_type, kind, doc_id)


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
