"""KP3.1R: test-only lifecycle isolation for pilot evaluation.

Correction: KP3.1 built the candidate snapshot by replacing authoritative
published documents with draft proposals, changing published-only retrieval
(66 -> 63) and mixing lifecycle effects into evaluation. KP3.1R keeps:

  View A - authoritative corpus index (untouched; published stays published)
  View B - isolated in-memory index (corpus minus replaced docs + staged drafts)
           used ONLY for internal inspection; never written anywhere
  View C - eligibility verification (drafts never customer-eligible)

No production code, admission policy or global loader configuration changes.
"""

import json
from pathlib import Path

from app.data.ffo import corpus as ffo_corpus
from app.data.ffo import garment_access

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / 'docs/validation/knowledge_expansion/pilot/kp2_batch01/staging/932a938a4d95f755'
TARGETS = {'dark-denim-jeans': 'term-dark-denim-jeans', 'beige': 'term-beige',
           'chelsea-boots': 'term-chelsea-boots'}


def staged_documents():
    return [json.loads(p.read_text(encoding='utf-8')) for p in sorted((STAGE / 'records').glob('*.json'))]


def authoritative_index():
    return ffo_corpus.build_index(ffo_corpus.load_documents())


def proposal_index():
    staged = staged_documents()
    ids = {d['doc_id'] for d in staged}
    base = [d for d in ffo_corpus.load_documents() if d['doc_id'] not in ids]
    return ffo_corpus.build_index(base + staged)


def test_authoritative_view_keeps_published_and_customer_eligibility():
    docs = ffo_corpus.load_documents()
    index = ffo_corpus.build_index(docs)
    assert len([d for d in docs if d.get('status') == 'published']) == 66
    for cid, doc_id in TARGETS.items():
        ident = garment_access.concept_identity(index, cid, index['by_id'][doc_id]['entity_kind'])
        assert ident is not None and ident['status'] == 'published' and ident['customer_eligible'] is True


def test_proposal_view_is_separate_draft_only():
    staged = staged_documents()
    assert len(staged) == 6 and all(d.get('status') == 'draft' for d in staged)
    index = proposal_index()
    for cid, doc_id in TARGETS.items():
        ident = garment_access.concept_identity(index, cid, index['by_id'][doc_id]['entity_kind'])
        assert ident is not None and ident['status'] == 'draft' and ident['customer_eligible'] is False
    # merged index still contains exactly one copy of each replaced doc
    ids = [d['doc_id'] for d in index['by_id'].values()]
    assert len(ids) == len(set(ids)) == 489


def test_no_replacement_or_duplication_in_authoritative_view():
    docs = ffo_corpus.load_documents()
    ids = [d['doc_id'] for d in docs]
    assert len(ids) == len(set(ids)) == 489
    index = ffo_corpus.build_index(docs)
    assert 'construction_notes' not in garment_access.concept_identity(index, 'dark-denim-jeans', 'garment')['payload']
    staging_root = STAGE.resolve()
    corpus_root = (ROOT / 'backend/app/data/ffo/knowledge').resolve()
    assert staging_root != corpus_root and corpus_root not in staging_root.parents


def test_reevaluate_affected_scenarios_with_isolated_views():
    a, b = authoritative_index(), proposal_index()
    results = {}
    for cid, doc_id in TARGETS.items():
        kind = a['by_id'][doc_id]['entity_kind']
        ia, ib = garment_access.concept_identity(a, cid, kind), garment_access.concept_identity(b, cid, kind)
        results[cid] = {
            'authoritative': {'status': ia['status'], 'customer_eligible': ia['customer_eligible'],
                              'payload_keys': sorted(ia['payload'].keys())},
            'isolated_proposal': {'status': ib['status'], 'customer_eligible': ib['customer_eligible'],
                                  'payload_keys': sorted(ib['payload'].keys())},
            'lifecycle_differs': ia['status'] != ib['status'],
            'payload_differs': ia['payload'] != ib['payload'],
        }
        assert results[cid]['lifecycle_differs'] is True
        assert results[cid]['isolated_proposal']['customer_eligible'] is False
    out = ROOT / 'docs/validation/knowledge_expansion/pilot/kp3_batch01/KP3_1R_TARGETED_VERIFICATION_RESULTS.json'
    out.write_text(json.dumps({'views': {'A_authoritative': 'corpus index (unchanged)',
                                        'B_isolated_proposal': 'in-memory corpus-minus-replaced + staged drafts',
                                        'C_customer_eligibility': 'covered by tests 1-3'},
                              'note': 'lifecycle differences are isolated from View A; no production state changed',
                              'scenarios': results}, indent=1), encoding='utf-8')
