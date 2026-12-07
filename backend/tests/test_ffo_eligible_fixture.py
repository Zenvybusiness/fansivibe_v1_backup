"""Isolated fixture authority and grooming projections for K8E.2."""

from copy import deepcopy
from dataclasses import asdict, dataclass, replace
import json

import pytest

from app.data.ffo import corpus, grooming_access
from app.data.ffo.eligibility import (
    Admission, Binding, Decision, Dependency, FixtureEligibility, FixtureRelease, Pin, Scope, Withdrawals,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


SCOPE = Scope("grooming", "conditional_guidance", ("eyebrow_refinement", "brows"))
PROFILE_SCOPE = Scope("grooming", "decision_evaluation", ("profile",))
ROOT = "rule-synthetic-brow"
CARE = "rule-synthetic-care"
SAFETY = "rule-synthetic-safety"
OPTIONAL = "rule-synthetic-optional"
CONSTRUCTION = "rule-synthetic-construction"
TERM = "term-synthetic-clean-shaven"
SIBLING = "unadmitted-sibling-marker"
OPTIONAL_TEXT = "unadmitted-optional-marker"
MARK = "Synthetic eligibility fixture"


def _rule(doc_id, claim_id, *, support="supported", local=(), kind="practical_guidance"):
    evidence = [{"kind": "local", "doc_id": name} for name in local]
    evidence.append({"kind": "external", "reference": "https://example.invalid/fixture", "locator": "Fixture paragraph"})
    return {
        "doc_id": doc_id, "doc_type": "rule", "entity_kind": "grooming",
        "status": "published", "version": 1, "language": "en",
        "provenance": {"source": MARK, "source_type": "INFERRED", "confidence": None},
        "payload": {"when": {"scope": SIBLING}, "effect": SIBLING},
        "claims": [{
            "claim_id": claim_id, "claim_type": kind, "statement": "Synthetic " + claim_id,
            "support": support, "evidence": evidence,
            "applicability": {"scope": "Fixture only", "conditions": {"region": "brows"}},
            "limitations": ["This is a fixture, not customer guidance."],
        }],
    }


def _pin(doc, claim_id=None):
    return Pin(doc["doc_id"], doc["version"], corpus.content_digest([doc]), claim_id)


@dataclass
class Fixture:
    documents: list[dict]
    release: FixtureRelease
    reviews: tuple[Decision, ...]
    usages: tuple[Decision, ...]
    authority: dict

    def boundary(self):
        return FixtureEligibility(
            self.documents, release=self.release, reviews=self.reviews, usages=self.usages,
            simulate_authority=lambda role, event, subject: self.authority.get((role, event)) == subject,
        )

    def authorize_fixture_release(self):
        self.authority["release", self.release.event_id] = self.release


class GroomingFixtureSource:
    """Domain selection over shared admission, with no legacy or customer fallback."""

    def __init__(self, boundary, objective_pin, term_pin):
        self.boundary = boundary
        self.objective_pin = objective_pin
        self.term_pin = term_pin

    def objective(self, objective, region, *, withdrawals):
        if (objective, region) != SCOPE.applicability:
            return Admission(reason="scope_not_supported")
        return self.exact_claim(self.objective_pin, SCOPE, withdrawals=withdrawals)

    def canonical_profile(self, canonical_id, *, withdrawals):
        if canonical_id != "grooming-synthetic-clean-shaven":
            return Admission(reason="scope_not_supported")
        return self.boundary.admit(self.term_pin, PROFILE_SCOPE, withdrawals=withdrawals)

    def exact_claim(self, pin, scope, *, withdrawals):
        return self.boundary.admit(pin, scope, withdrawals=withdrawals)


@pytest.fixture(scope="module")
def real_documents():
    return corpus.load_documents()


@pytest.fixture(scope="module")
def fixture_documents(real_documents):
    root = _rule(ROOT, "arrange", support="limited", local=(CARE, OPTIONAL))
    root["claims"].append(_rule(ROOT, SIBLING, support="unknown")["claims"][0])
    optional = _rule(OPTIONAL, "extra")
    optional["claims"][0]["statement"] = OPTIONAL_TEXT
    term = deepcopy(next(doc for doc in real_documents if doc["doc_id"] == "term-grooming-clean-shaven"))
    published = next(doc for doc in real_documents if doc["doc_id"] == "term-denim")
    # Carry an existing schema-valid numeric value into the synthetic term only.
    term.update(doc_id=TERM, status="published", canonical_id="grooming-synthetic-clean-shaven",
                provenance={**published["provenance"], "source": MARK})
    term["payload"]["profile"]["claim_references"] = [{
        "doc_id": CONSTRUCTION, "revision": 1, "claim_id": "construction",
        "role": "construction", "essential": True,
    }]
    return [
        root, _rule(CARE, "care", local=(SAFETY,)), _rule(SAFETY, "stop"), optional,
        _rule(CONSTRUCTION, "construction", kind="construction"), term,
    ]


def _fixture(documents, *, scope=SCOPE, generation=1):
    docs = deepcopy(documents)
    by_id = {doc["doc_id"]: doc for doc in docs}
    arrange, care, safety, extra, construction, term = (
        _pin(by_id[name], claim_id) for name, claim_id in (
            (ROOT, "arrange"), (CARE, "care"), (SAFETY, "stop"), (OPTIONAL, "extra"),
            (CONSTRUCTION, "construction"), (TERM, None),
        )
    )
    bindings = (
        Binding(arrange, scope, (Dependency(care, "essential"), Dependency(extra, "optional"))),
        Binding(care, scope, (Dependency(safety, "essential"),)),
        Binding(safety, scope), Binding(extra, scope),
        Binding(construction, PROFILE_SCOPE), Binding(term, PROFILE_SCOPE, (Dependency(construction, "essential"),)),
    )
    release = FixtureRelease("synthetic-release", "simulated-release", corpus.content_digest(docs), generation,
                             bindings, frozenset((bindings[0], bindings[-1])))
    reviews = tuple(Decision(f"simulated-review-{i}", b) for i, b in enumerate(bindings))
    usages = tuple(Decision(f"simulated-usage-{i}", b) for i, b in enumerate(bindings))
    authority = {
        (role, decision.event_id): decision.binding
        for role, decisions in (("review", reviews), ("usage", usages))
        for decision in decisions
    }
    fixture = Fixture(docs, release, reviews, usages, authority)
    fixture.authorize_fixture_release()
    return fixture


@pytest.fixture
def fixture(fixture_documents):
    return _fixture(fixture_documents)


def _admit(fixture, pins=None, *, scope=SCOPE, withdrawals=Withdrawals(1)):
    root = fixture.release.members[0].pin if pins is None else pins
    return fixture.boundary().admit(root, scope, withdrawals=withdrawals)


def _rebind(fixture, old, new):
    """Reissue fixture-only review, usage and release events for a structural test."""
    fixture.release = replace(fixture.release, members=tuple(new if b == old else b for b in fixture.release.members),
                              roots=frozenset(new if b == old else b for b in fixture.release.roots))
    for attr, role in (("reviews", "review"), ("usages", "usage")):
        decisions = tuple(replace(d, binding=new) if d.binding == old else d for d in getattr(fixture, attr))
        setattr(fixture, attr, decisions)
        fixture.authority.update({(role, d.event_id): d.binding for d in decisions})
    fixture.authorize_fixture_release()


def test_01_valid_transitive_admission_and_grooming_access(fixture):
    root, *_, term = fixture.release.members
    source = GroomingFixtureSource(fixture.boundary(), root.pin, term.pin)
    result = source.objective("eyebrow_refinement", "brows", withdrawals=Withdrawals(1))
    assert result.synthetic and not result.customer_eligible and result.reason is None
    assert result.projection["claim"]["applicability"]["conditions"] == {"region": "brows"}
    care = result.projection["dependencies"][0]["knowledge"]
    assert care["dependencies"][0]["knowledge"]["claim"]["claim_id"] == "stop"
    assert result.projection["claim"]["limitations"] == ["This is a fixture, not customer guidance."]
    parent = source.canonical_profile("grooming-synthetic-clean-shaven", withdrawals=Withdrawals(1))
    assert parent.projection["construction"]["regions"]["overall"]["coverage"] == "none"
    assert parent.projection["dependencies"][0]["knowledge"]["claim"]["claim_id"] == "construction"
    assert source.canonical_profile("grooming-clean-shaven", withdrawals=Withdrawals(1)).projection is None
    assert source.objective("eyebrow_refinement", "chin", withdrawals=Withdrawals(1)).projection is None


@pytest.mark.parametrize("status", ["draft", "reviewed"], ids=["02-draft", "03-reviewed"])
def test_ineligible_lifecycle_even_with_fixture_decisions(fixture_documents, status):
    docs = deepcopy(fixture_documents)
    docs[0]["status"] = status
    assert _admit(_fixture(docs)).reason == "lifecycle_ineligible"


@pytest.mark.parametrize(("role", "expected"), [
    ("review", "review_not_authorized"), ("usage", "usage_not_authorized"), ("release", "release_not_authorized"),
], ids=["04-invalid-reviewer", "05-missing-usage", "06-missing-release"])
def test_separate_authority_gates(fixture, role, expected):
    for key in tuple(fixture.authority):
        if key[0] == role:
            fixture.authority.pop(key)
    assert _admit(fixture).reason == expected


def test_07_stale_content_even_with_new_fixture_release(fixture):
    fixture.documents[0]["claims"][0]["limitations"] = ["Changed under the old review"]
    assert _admit(fixture).reason == "stale_release_content"
    fixture.release = replace(fixture.release, corpus_digest=corpus.content_digest(fixture.documents))
    fixture.authorize_fixture_release()
    assert _admit(fixture).reason == "content_mismatch"


def test_08_dependency_revision_not_substituted(fixture):
    fixture.documents[1]["version"] = 2
    fixture.release = replace(fixture.release, corpus_digest=corpus.content_digest(fixture.documents))
    fixture.authorize_fixture_release()
    assert _admit(fixture).reason == "revision_mismatch"


def test_09_missing_transitive_essential_dependency(fixture):
    safety = fixture.release.members[2]
    fixture.release = replace(fixture.release, members=tuple(b for b in fixture.release.members if b != safety))
    fixture.authorize_fixture_release()
    assert _admit(fixture).reason == "dependency_not_authorized"


def test_10_optional_dependency_is_omitted_without_leaking(fixture):
    fixture.authority.pop(("usage", fixture.usages[3].event_id))
    result = _admit(fixture)
    assert result.reason is None and result.omitted_optional == 1
    wire = json.dumps(asdict(result))
    assert OPTIONAL not in wire and OPTIONAL_TEXT not in wire and SIBLING not in wire
    assert "payload" not in wire and "rule_when" not in wire


@pytest.mark.parametrize("purpose", ["explanation", "decision_evaluation", "ranking"])
def test_11_12_limited_scope(fixture_documents, purpose):
    fixture = _fixture(fixture_documents)
    assert _admit(fixture).projection
    assert _admit(fixture, scope=replace(SCOPE, applicability=("eyebrow_refinement", "chin"))).projection is None
    other = replace(SCOPE, purpose=purpose)
    result = _admit(_fixture(fixture_documents, scope=other), scope=other)
    assert result.reason == ("purpose_not_supported" if purpose == "ranking" else "limited_scope_not_supported")


@pytest.mark.parametrize("scenario", ["unknown", "conflicting"])
def test_13_unsupported_essential_holds_root(fixture_documents, scenario):
    docs = deepcopy(fixture_documents)
    if scenario == "unknown":
        docs[2]["claims"][0]["support"] = "unknown"
    fixture = _fixture(docs)
    if scenario == "conflicting":
        fixture.release = replace(fixture.release, conflicting=frozenset({fixture.release.members[2].pin}))
        fixture.authorize_fixture_release()
    assert _admit(fixture).reason == ("unsupported_claim" if scenario == "unknown" else "conflicting_knowledge")


def test_14_17_withdrawal_and_rollback(fixture):
    root, care, *_ = fixture.release.members
    boundary = fixture.boundary()
    assert boundary.admit(root.pin, SCOPE, withdrawals=Withdrawals(1)).projection
    assert boundary.admit(root.pin, SCOPE, withdrawals=Withdrawals(
        1, releases=frozenset({fixture.release.release_id}),
    )).reason == "withdrawn_release"
    claim = (care.pin.document_id, care.pin.revision, care.pin.claim_id)
    assert boundary.admit(root.pin, SCOPE, withdrawals=Withdrawals(
        1, claims=frozenset({claim}),
    )).reason == "withdrawn_knowledge"
    current = Withdrawals(2, claims=frozenset({claim}))
    assert boundary.admit(root.pin, SCOPE, withdrawals=current).reason == "stale_withdrawal_generation"
    fixture.release = replace(fixture.release, withdrawal_generation=2)
    fixture.authorize_fixture_release()
    assert _admit(fixture, withdrawals=current).reason == "withdrawn_knowledge"
    assert boundary.admit(root.pin, SCOPE, withdrawals=current).projection is None


def test_16_changed_receipts_revalidated_and_cannot_elevate_a_dependency(fixture):
    assert _admit(fixture).projection
    fixture.usages = ()
    assert _admit(fixture).reason == "usage_not_authorized"
    # Editing the root set cannot inherit the original release event.
    fixture.release = replace(fixture.release, roots=frozenset({fixture.release.members[1]}))
    assert _admit(fixture, fixture.release.members[1].pin).reason == "release_not_authorized"


def test_18_historical_lookup_is_not_live_admission(fixture_documents):
    docs = deepcopy(fixture_documents)
    docs[-1]["status"] = "deprecated"
    fixture = _fixture(docs)
    assert corpus.lookup_historical_term(corpus.build_index(docs), docs[-1]["canonical_id"])
    result = _admit(fixture, fixture.release.members[-1].pin, scope=PROFILE_SCOPE)
    assert result.reason == "lifecycle_ineligible"


def test_19_same_use_has_no_owner_authorization_input(fixture):
    root, *_, term = fixture.release.members
    source = GroomingFixtureSource(fixture.boundary(), root.pin, term.pin)
    results = []
    for request in ({"owner": None}, {"owner": "synthetic-account"}):
        request.update(objective="eyebrow_refinement", region="brows")
        results.append(source.objective(request["objective"], request["region"], withdrawals=Withdrawals(1)))
    assert results[0] == results[1] and results[0].projection
    assert not results[0].customer_eligible


def test_20_real_published_index_and_internal_drafts_unchanged(real_documents, fixture):
    index = corpus.build_index(real_documents)
    before = corpus.content_digest(real_documents)
    customer = corpus.customer_canonical_index(index)
    assert (len(customer["by_canonical"]), len(customer["aliases"])) == (54, 10)
    result = grooming_access.general_grooming(index, objective="eyebrow_refinement", region="brows")
    assert result["claims"] and not result["customer_eligible"]
    assert all(item["document_status"] == "draft" and not item["customer_eligible"] for item in result["claims"])
    assert corpus.content_digest(real_documents) == before
    with pytest.raises(ValueError, match="explicitly synthetic"):
        FixtureEligibility(real_documents, release=fixture.release, reviews=(), usages=(),
                           simulate_authority=lambda *args: True)


def test_exact_claim_cannot_promote_sibling_or_dependency(fixture):
    root, care, *_ = fixture.release.members
    source = GroomingFixtureSource(fixture.boundary(), root.pin, fixture.release.members[-1].pin)
    for forged in (care.pin, replace(root.pin, claim_id=SIBLING), replace(root.pin, revision=2)):
        assert source.exact_claim(forged, SCOPE, withdrawals=Withdrawals(1)).reason == "root_not_authorized"
    result = source.exact_claim(root.pin, SCOPE, withdrawals=Withdrawals(1))
    assert SIBLING not in json.dumps(asdict(result))
    assert OPTIONAL_TEXT in json.dumps(asdict(result))
    assert not result.customer_eligible


def test_unresolved_or_ambiguous_local_edge_rejected(fixture):
    root = fixture.release.members[0]
    _rebind(fixture, root, replace(root, dependencies=(root.dependencies[0],) * 2))
    assert _admit(fixture).reason == "unresolved_dependency_edges"


def test_cycle_rejected(fixture_documents):
    docs = deepcopy(fixture_documents)
    docs[2]["claims"][0]["evidence"].append({"kind": "local", "doc_id": CARE})
    fixture = _fixture(docs)
    _, care, safety, *_ = fixture.release.members
    _rebind(fixture, safety, replace(safety, dependencies=(Dependency(care.pin, "essential"),)))
    assert _admit(fixture).reason == "dependency_cycle"


def test_profile_essential_cannot_be_relabelled_optional(fixture):
    term = fixture.release.members[-1]
    _rebind(fixture, term, replace(term, dependencies=(replace(term.dependencies[0], role="optional"),)))
    assert _admit(fixture, term.pin, scope=PROFILE_SCOPE).reason == "unresolved_dependency_edges"


def test_fixture_has_no_route_or_startup_registration():
    from pathlib import Path

    app = Path(__file__).resolve().parents[1] / "app"
    reference = "app.data.ffo.eligibility"
    assert reference not in (app / "main.py").read_text(encoding="utf-8")
    assert all(reference not in entry.read_text(encoding="utf-8") for entry in (app / "api").rglob("*.py"))
    source = CatalogKnowledgeSource()
    assert [item.id for item in source.retrieve_grooming_looks()] == [
        "structured_goatee", "classic_stubble", "full_beard", "goatee_with_mustache",
    ]


def test_snapshot_and_projection_cannot_be_mutated_by_a_caller(fixture):
    boundary = fixture.boundary()
    root = fixture.release.members[0].pin
    result = boundary.admit(root, SCOPE, withdrawals=Withdrawals(1))
    result.projection["claim"]["applicability"]["conditions"]["region"] = "changed"
    fixture.documents[0]["claims"][0]["statement"] = "Changed outside the snapshot"
    repeat = boundary.admit(root, SCOPE, withdrawals=Withdrawals(1))
    assert repeat.projection["claim"]["applicability"]["conditions"] == {"region": "brows"}
    assert repeat.projection["claim"]["statement"] == "Synthetic arrange"


def test_synthetic_marker_is_mandatory(fixture):
    fixture.release = replace(fixture.release, synthetic=False)
    fixture.authorize_fixture_release()
    with pytest.raises(ValueError, match="explicitly synthetic"):
        fixture.boundary()
