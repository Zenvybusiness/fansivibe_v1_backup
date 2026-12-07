from copy import deepcopy

import pytest

from app.data.ffo import corpus, list_schemas


BATCH = "grooming-k8a1"
K8A2_RULES = {
    "rule-grooming-growth-requirements",
    "rule-grooming-growth-uncertainty",
    "rule-grooming-facial-visual-effects",
}
K8A3_RULES = {
    "rule-grooming-maintenance-routine",
    "rule-grooming-trim-technique-and-tools",
    "rule-grooming-maintenance-practicality",
    "rule-grooming-transformations",
    "rule-grooming-constrained-alternatives",
}
K8A3_SCENARIOS = {
    "full_beard_low_time_unknown_tools": (
        "rule-grooming-constrained-alternatives",
        "shorter-is-not-automatically-lower-upkeep",
    ),
    "full_beard_workplace_context": (
        "rule-grooming-maintenance-practicality",
        "workplace-acceptance-is-context-specific",
    ),
    "stubble_zero_weekly_maintenance": (
        "rule-grooming-maintenance-routine",
        "zero-maintenance-is-known-zero",
    ),
    "goatee_zero_budget_no_trimmer": (
        "rule-grooming-constrained-alternatives",
        "zero-budget-excludes-new-purchases",
    ),
    "moustache_lip_interference": (
        "rule-grooming-trim-technique-and-tools",
        "moustache-lip-line-trim",
    ),
    "sideburn_scalp_transition": (
        "rule-grooming-trim-technique-and-tools",
        "sideburn-blend-technique",
    ),
    "patchy_full_beard": (
        "rule-grooming-constrained-alternatives",
        "patchy-alternatives-do-not-invent-fullness",
    ),
    "long_full_beard_to_short": (
        "rule-grooming-trim-technique-and-tools",
        "start-longer-and-step-down",
    ),
    "full_beard_to_moustache": (
        "rule-grooming-transformations",
        "full-beard-to-moustache-clears-lower-face",
    ),
    "clean_shaven_to_stubble": (
        "rule-grooming-transformations",
        "clean-to-visible-hair-requires-regrowth",
    ),
    "sensitive_skin": (
        "rule-grooming-maintenance-practicality",
        "sensitive-skin-gentle-and-test",
    ),
    "known_zero_tools": (
        "rule-grooming-constrained-alternatives",
        "unknown-tools-not-no-tools",
    ),
    "daily_weekly_split": (
        "rule-grooming-maintenance-practicality",
        "daily-and-weekly-time-are-separate",
    ),
    "over_trim_recovery": (
        "rule-grooming-maintenance-practicality",
        "stop-before-over-trimming",
    ),
}
FAMILY_CLAIMS = {
    "clean_shaven": "clean-shaven-regional-requirement",
    "stubble": "stubble-regional-requirement",
    "goatee": "goatee-regional-requirement",
    "full_beard": "full-beard-regional-requirement",
    "moustache": "moustache-regional-requirement",
    "sideburns": "sideburns-and-mutton-chops-regional-requirement",
    "mutton_chops": "sideburns-and-mutton-chops-regional-requirement",
    "soul_patch": "soul-patch-regional-requirement",
}


def _docs():
    return corpus.load_documents()


def _terms(docs):
    return [d for d in docs if d["doc_type"] == "term" and d.get("entity_kind") == "grooming"]


def _batch_terms(docs):
    return [d for d in _terms(docs) if d["payload"].get("catalog_batch") == BATCH]


def _rules(docs):
    return [d for d in docs if d["doc_type"] == "rule" and d["doc_id"].startswith("rule-grooming-")]


def test_named_constructions_keep_their_regional_requirements():
    index = corpus.build_index(_docs())
    by_id = index["by_id"]
    for name, region, coverage in [
        ("mutton-chops", "moustache", "none"),
        ("friendly-mutton-chops", "moustache", "full"),
        ("chin-curtain-beard", "moustache", "none"),
        ("circle-beard", "moustache", "full"),
    ]:
        profile = by_id[f"term-grooming-{name}"]["payload"]["profile"]
        assert profile["construction"]["regions"][region]["coverage"] == coverage

    growth = by_id["rule-grooming-growth-requirements"]
    assert "construction-specific requirement" in growth["payload"]["when"]["comparison"]
    chops = next(
        claim for claim in growth["claims"]
        if claim["claim_id"] == "sideburns-and-mutton-chops-regional-requirement"
    )
    assert "Friendly mutton chops retain a connected moustache" in (
        chops["applicability"]["conditions"]["moustache"]
    )
    changes = {
        claim["claim_id"]: claim for claim in by_id["rule-grooming-transformations"]["claims"]
    }
    assert "Friendly mutton chops retain the connected moustache" in (
        changes["narrower-styles-clear-specific-regions"]["statement"]
    )
    assert "selected construction determines upper-lip retention" in (
        changes["full-beard-to-goatee-clears-cheeks"]["statement"]
    )


def test_general_grooming_rules_are_independent_drafts_with_bounded_evidence():
    index = corpus.build_index(_docs())
    by_id = index["by_id"]
    prefix = "rule-general-grooming-"
    rules = {
        doc_id.removeprefix(prefix): doc
        for doc_id, doc in by_id.items()
        if doc_id.startswith(prefix) and not doc_id.startswith(prefix + "practice-")
    }
    assert set(rules) == {
        "appearance-and-objectives", "brows", "sideburns",
        "facial-and-neck-boundaries", "skin-comfort", "combined-appearance",
    }
    assert all(not doc_id.startswith("term-general-grooming-") for doc_id in by_id)
    for rule in rules.values():
        assert rule["doc_type"] == "rule"
        assert rule["entity_kind"] == "grooming"
        assert rule["status"] == "draft"
        assert rule["version"] == 1
        assert rule["provenance"]["confidence"] is None
        assert not corpus.is_customer_evidence(rule, index)
        assert set(rule["payload"]["when"]) == {"scope"}
        for claim in rule["claims"]:
            assert claim["applicability"]["conditions"]
            assert claim["limitations"]
            if claim["support"] == "unknown":
                assert claim["evidence"] is None
                continue
            assert claim["evidence"]
            for evidence in claim["evidence"]:
                if evidence["kind"] == "local":
                    assert by_id[evidence["doc_id"]]["version"] == 1
                else:
                    assert evidence["locator"]


def test_grooming_batch_counts_and_draft_envelope():
    docs = _docs()
    terms = _batch_terms(docs)
    construction_ids = {
        "rule-grooming-stubble-construction",
        "rule-grooming-goatee-construction",
        "rule-grooming-beard-construction",
        "rule-grooming-moustache-construction",
        "rule-grooming-sideburns-and-mutton-chops-construction",
        "rule-grooming-terminology-boundaries",
    }
    rules = [rule for rule in _rules(docs) if rule["doc_id"] in construction_ids]
    assert {rule["doc_id"] for rule in rules} == construction_ids
    assert len(terms) == 38
    assert sum(t["payload"]["catalog_classification"] == "named_variation" for t in terms) == 20
    for doc in terms + rules:
        assert doc["status"] == "draft"
        assert doc["version"] == 1
        assert doc["provenance"]["confidence"] is None
    assert all(t["payload"]["profile"]["claim_references"] for t in terms)
    assert all(r["claims"] for r in rules)


def test_grooming_profiles_reject_invalid_structure():
    docs = {d["doc_id"]: d for d in _docs()}
    term = deepcopy(docs["term-grooming-full-beard"])
    term["payload"]["profile"]["family"] = "beard"
    assert corpus.validate_document(term)
    term = deepcopy(docs["term-grooming-full-beard"])
    term["payload"]["profile"]["construction"]["regions"]["front"] = {"coverage": "full"}
    assert corpus.validate_document(term)
    term = deepcopy(docs["term-grooming-full-beard"])
    term["payload"]["profile"]["construction"]["regions"]["cheeks"]["coverage"] = "patchy"
    assert corpus.validate_document(term)
    term = deepcopy(docs["term-grooming-full-beard"])
    ref = term["payload"]["profile"]["claim_references"][0]
    ref["role"] = "styling"
    assert corpus.validate_document(term)
    term = deepcopy(docs["term-grooming-full-beard"])
    term["payload"]["profile"]["claim_references"][0]["doc_id"] = (
        "rule-hairstyle-short-crop-batch-construction"
    )
    with pytest.raises(corpus.CorpusError, match="compatible rule"):
        corpus.build_index([term, docs["rule-hairstyle-short-crop-batch-construction"]])


def test_named_variations_pin_same_family_parents():
    terms = _batch_terms(_docs())
    by_canonical = {t["canonical_id"]: t for t in terms}
    variations = [
        t for t in terms if t["payload"]["catalog_classification"] == "named_variation"
    ]
    assert len(variations) == 20
    for term in variations:
        pin = term["payload"]["variant_of"]
        parent = by_canonical[pin["canonical_id"]]
        assert pin["revision"] == parent["version"]
        assert parent["payload"]["profile"]["family"] == term["payload"]["profile"]["family"]
        assert parent["payload"].get("variant_of") is None
    for term in terms:
        if term["payload"]["catalog_classification"] == "independent":
            assert "variant_of" not in term["payload"]


def test_grooming_batch_stays_out_of_customer_scope():
    docs = _docs()
    full = corpus.build_index(docs)
    current = corpus.customer_canonical_index(full)
    assert len(current["by_canonical"]) == 54
    for term in _terms(docs):
        assert corpus.resolve_concept(full, term["canonical_id"], entity_kind="grooming").kind == "exact"
        assert corpus.resolve_concept(current, term["canonical_id"], entity_kind="grooming").kind == "unknown"
        assert corpus.lookup_historical_term(full, term["canonical_id"]) is None


def test_unresolved_labels_and_modifiers_are_not_terms():
    docs = _docs()
    canonical = {t["canonical_id"] for t in _terms(docs)}
    assert canonical.isdisjoint({
        "grooming-corporate-beard",
        "grooming-yeardley",
        "grooming-faded-beard",
        "grooming-disconnected-beard",
    })
    rule = next(d for d in docs if d["doc_id"] == "rule-grooming-terminology-boundaries")
    claim_ids = {c["claim_id"] for c in rule["claims"]}
    assert {
        "corporate-beard-length-conflict",
        "yeardley-style-label",
        "faded-beard-modifier",
        "disconnected-beard-modifier",
    } <= claim_ids


def test_grooming_k8a2_rules_are_draft_and_family_complete():
    docs = _docs()
    by_id = {d["doc_id"]: d for d in docs}
    rules = {d["doc_id"]: d for d in _rules(docs)}
    terms = _batch_terms(docs)
    assert K8A2_RULES <= rules.keys()
    assert len(list_schemas()) == 27
    growth = rules["rule-grooming-growth-requirements"]
    assert set(growth["payload"]["when"]["families"]) == set(FAMILY_CLAIMS)
    assert {t["payload"]["profile"]["family"] for t in terms} == set(FAMILY_CLAIMS)
    for rule_id in K8A2_RULES:
        rule = rules[rule_id]
        assert rule["status"] == "draft"
        assert rule["version"] == (2 if rule_id == "rule-grooming-growth-requirements" else 1)
        assert rule["provenance"]["confidence"] is None
        assert rule["doc_type"] == "rule"
        assert rule["entity_kind"] == "grooming"
        claim_ids = [c["claim_id"] for c in rule["claims"]]
        assert claim_ids and len(claim_ids) == len(set(claim_ids))
        for claim in rule["claims"]:
            assert claim["statement"].strip()
            assert claim["support"] in {"unknown", "limited", "supported"}
            assert "evidence" in claim
            if claim["support"] == "supported":
                assert claim["evidence"]
            for evidence in claim.get("evidence") or ():
                if evidence["kind"] == "local":
                    assert evidence["doc_id"] in by_id


def test_grooming_k8a2_growth_and_visual_claims_cover_required_scenarios():
    rules = {d["doc_id"]: d for d in _rules(_docs())}
    growth_claims = {
        c["claim_id"] for c in rules["rule-grooming-growth-requirements"]["claims"]
    }
    assert set(FAMILY_CLAIMS.values()) <= growth_claims
    uncertainty_claims = {
        c["claim_id"] for c in rules["rule-grooming-growth-uncertainty"]["claims"]
    }
    assert {
        "coverage-pattern-is-coarse",
        "clean-shaven-does-not-prove-capacity",
        "growth-time-is-not-a-guarantee",
        "visible-fullness-is-not-density",
        "conflicting-coverage-stays-unresolved",
        "patchiness-is-not-a-diagnosis",
    } <= uncertainty_claims
    visual_claims = {
        c["claim_id"] for c in rules["rule-grooming-facial-visual-effects"]["claims"]
    }
    assert {
        "lower-face-length-option",
        "lateral-width-option",
        "jaw-edge-definition",
        "lower-outline-shape",
        "angularity-softness-option",
        "moustache-lip-visibility",
        "sideburn-hair-join",
        "compact-silhouette-option",
        "face-shape-heuristics-are-not-rules",
        "combined-hair-beard-effect-unassessed",
        "beard-eyewear-effect-unassessed",
    } <= visual_claims
    assert "visible-fullness-is-not-density" in uncertainty_claims
    assert "connection-is-a-construction-choice" in growth_claims


def test_grooming_k8a2_rules_stay_out_of_customer_scope():
    docs = _docs()
    full = corpus.build_index(docs)
    current = corpus.customer_canonical_index(full)
    assert len(current["by_canonical"]) == 54
    assert len(current["aliases"]) == 10
    for rule_id in K8A2_RULES:
        assert rule_id in full["by_id"]
        assert all(
            doc["doc_id"] != rule_id for doc in current["by_canonical"].values()
        )
        assert corpus.resolve_concept(full, rule_id, entity_kind="grooming").kind == "unknown"


def test_grooming_k8a3_rules_are_draft_and_family_complete():
    docs = _docs()
    by_id = {d["doc_id"]: d for d in docs}
    rules = {d["doc_id"]: d for d in _rules(docs)}
    assert K8A3_RULES <= rules.keys()
    for rule_id in K8A3_RULES:
        rule = rules[rule_id]
        assert rule["status"] == "draft"
        assert rule["version"] == (2 if rule_id == "rule-grooming-transformations" else 1)
        assert rule["provenance"]["confidence"] is None
        assert rule["doc_type"] == "rule"
        assert rule["entity_kind"] == "grooming"
        assert set(rule["payload"]["when"]["families"]) == set(FAMILY_CLAIMS)
        claim_ids = [c["claim_id"] for c in rule["claims"]]
        assert claim_ids and len(claim_ids) == len(set(claim_ids))
        for claim in rule["claims"]:
            assert claim["statement"].strip()
            assert claim["support"] in {"unknown", "limited", "supported"}
            assert claim["applicability"]
            assert claim["limitations"]
            if claim["support"] == "supported":
                assert claim["evidence"]
            for evidence in claim.get("evidence") or ():
                if evidence["kind"] == "local":
                    assert evidence["doc_id"] in by_id


def test_grooming_k8a3_scenarios_resolve_to_claims():
    rules = {d["doc_id"]: d for d in _rules(_docs())}
    assert len(K8A3_SCENARIOS) == 14
    assert {doc_id for doc_id, _ in K8A3_SCENARIOS.values()} == K8A3_RULES
    for name, (doc_id, claim_id) in K8A3_SCENARIOS.items():
        claim_ids = {c["claim_id"] for c in rules[doc_id]["claims"]}
        assert claim_id in claim_ids, name


def test_grooming_k8a3_rules_stay_out_of_customer_scope():
    docs = _docs()
    full = corpus.build_index(docs)
    current = corpus.customer_canonical_index(full)
    assert len(current["by_canonical"]) == 54
    assert len(current["aliases"]) == 10
    for rule_id in K8A3_RULES:
        assert rule_id in full["by_id"]
        assert all(
            doc["doc_id"] != rule_id for doc in current["by_canonical"].values()
        )
        assert corpus.resolve_concept(full, rule_id, entity_kind="grooming").kind == "unknown"
