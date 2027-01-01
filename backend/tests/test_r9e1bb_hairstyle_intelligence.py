"""Bounded real-corpus R4B guidance and negative controls for R9E-1B-B."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path

import pytest

from app.application.knowledge_resolution import resolve_domain_knowledge
from app.domain.services.context_builder import ContextBuilder, RequestContext
from app.domain.services.knowledge_resolver import KnowledgeQuery
from scripts import dev_knowledge as dk

OUT = Path(__file__).resolve().parents[2] / 'docs/validation/knowledge_expansion/ke6/r9e1bb'


@pytest.fixture(scope='module')
def snapshot():
    base, overlay, docs, index, base_ids = dk.merged(dk.DEFAULT_ROOT)
    dk.customer_boundary(dk.DEFAULT_ROOT, base, overlay, index, base_ids)
    return base, docs, index


def evaluate(context, docs, queries):
    index = dk.corpus.build_index(docs)
    combined = resolve_domain_knowledge(context, decision_task='hairstyle_recommendation', domain='hair',
        queries=queries, corpus_documents=docs, isolated_inspection=True, usage_purpose='internal_inspection')
    signals = dk.build_hairstyle_signals(combined, index)
    result = dk._evaluate_pilot_scenario(context, docs, index, signals, queries)
    result['practical_contributions'] = [c for s in signals.values() for c in s['contributions']
                                       if any(i.startswith('draft-r9e1bb-') for i in c['claim_ids'])]
    return result, combined


def test_four_matched_scenarios_consume_new_claims_without_new_score(snapshot, tmp_path):
    base, docs, _ = snapshot
    updated = {row['doc_id'] for row in json.loads((OUT/'evidence_inventory.json').read_text())['updates']}
    original = {d['doc_id']:d for d in base}
    before = [original[d['doc_id']] if d['doc_id'] in updated else d for d in docs]
    cases = (
        ('office_low_maintenance', 'classic_pompadour', {'hair_length_category':'medium'}, 'office', 3),
        ('short_to_longer_style', 'classic_pompadour', {'hair_length_category':'short','hair_length_cm':2}, None, None),
        ('known_growth_direction', 'side_part', {'hair_growth_direction':'forward','cowlick_present':True}, None, None),
        ('missing_appearance', 'textured_quiff', {}, None, None),
    )
    traces=[]
    for name, candidate, profile, occasion, minutes in cases:
        context=ContextBuilder.build(style_profile=profile,preferred_look_ids=(candidate,),
            request_context=RequestContext(occasion=occasion,request_styling_minutes=minutes))
        queries=dk._pilot_queries({'preferred':(candidate,)})
        baseline,_=evaluate(context,base,queries)
        prior,_=evaluate(context,before,queries)
        development,_=evaluate(context,docs,queries)
        assert not baseline['practical_contributions'] and not prior['practical_contributions']
        assert development['practical_contributions']
        assert all(c['weight']==0 for c in development['practical_contributions'])
        assert [(x['id'],x['score']) for x in prior['rankings']]==[(x['id'],x['score']) for x in development['rankings']]
        candidate_result=next(x for x in development['rankings'] if x['id']==candidate)
        assert all(c['reason'] in candidate_result['reasons'] for c in development['practical_contributions'])
        assert all(any(t['consumed_by_evaluator'] and t['requested']==c['doc_id']
                       for t in development['knowledge_trace']) for c in development['practical_contributions'])
        if name=='missing_appearance':
            contribution=development['practical_contributions'][0]
            assert not contribution['personal_fields']
            assert len(contribution['missing_personal_fields'])==3
        traces.append(dict(scenario=name,inputs=dict(profile=profile,preferred_look=candidate,occasion=occasion,styling_minutes=minutes),
                           authoritative=baseline,development_before_batch=prior,development=development))
    (tmp_path/'scenario_results.json').write_text(json.dumps(traces,indent=2,default=str)+'\n',encoding='utf-8')


def test_practical_guidance_requires_resolved_evidence_and_respects_exclusion(snapshot):
    _,docs,index=snapshot
    queries=dk._pilot_queries({'preferred':('side_part',)})
    context=ContextBuilder.build(preferred_look_ids=('side_part',),excluded_look_ids=('side_part',))
    combined=resolve_domain_knowledge(context,decision_task='hairstyle_recommendation',domain='hair',queries=queries,
        corpus_documents=docs,isolated_inspection=True,usage_purpose='internal_inspection')
    assert not dk.build_hairstyle_signals(combined,index).get('side_part')
    context=ContextBuilder.build(preferred_look_ids=('side_part',))
    combined=resolve_domain_knowledge(context,decision_task='hairstyle_recommendation',domain='hair',queries=queries,
        corpus_documents=docs,isolated_inspection=True,usage_purpose='internal_inspection')
    for support in ('unsupported','unknown'):
        items=tuple(replace(item,claims=tuple(replace(c,support=support) if c.claim_id=='draft-r9e1bb-05' else c
                    for c in item.claims)) for item in combined.knowledge_result.items)
        denied=replace(combined,knowledge_result=replace(combined.knowledge_result,items=items))
        assert not any(c['need']=='growth' for s in dk.build_hairstyle_signals(denied,index).values() for c in s['contributions'])
    ordinary=resolve_domain_knowledge(context,decision_task='hairstyle_recommendation',domain='hair',queries=queries,
        corpus_documents=docs)
    assert not any(c['need']=='growth' for s in dk.build_hairstyle_signals(ordinary,index).values() for c in s['contributions'])


@pytest.mark.parametrize('environment',['production','staging'])
def test_practical_builder_rejects_customer_environments(monkeypatch,environment):
    monkeypatch.setenv('FANSIVIBE_ENV',environment)
    with pytest.raises(SystemExit,match='disabled in production/staging'):
        dk.build_hairstyle_signals(None,{})
