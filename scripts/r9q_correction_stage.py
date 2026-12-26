"""Prepare the scoped R9Q-C draft corrections through the existing GG3 commit."""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import gettempdir

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path[:0] = [str(BACKEND), str(BACKEND / "scripts")]

import dev_knowledge as dk
from app.data.ffo import corpus
from app.data.ffo import staging_governance as gg

KNOWLEDGE_ROOT = ROOT / "dev_knowledge"
BASE_DIGEST = dk.BASE_DIGEST
REPLACED_BATCHES = (
    "e575f106338c62d8ac3d6cbc0cc71d966c10b6a66edc67ef8c698098435169c7",
    "08b01452aa7186616d852e758c2e3fd5c9a3d2a98eefe4c5257443da46986717",
    "4b5c70947321ba44fce86d75d1f036e6af75f074b16e1c505634bf6b90d3d6ec",
    "619daa9de44a2f4458fe33f8f461a97c73b6674e5aa53906034cefcb2613c9c9",
    "c96dbc447565bbbb304cf7ffcd67c88cc426fa981fa55aaec43620572c2da217",
    "e9424a96a85dc6fcb817399667660bf6d6e30ff63e887931bd5702296aecea93",
    "b50d7c9e2b4ea046f33bff6f5a91a6e3c0fd3262b45cebfc906763c225cfbb13",
    "9f28c012cb9097dfa38c514470179fc183d1d1a0b374a21683c1d08c7b68ddf6",
)
HELD_DOCS = {
    "rel-ke9c-u1-backpack-contrasts-messenger",
    "rel-ke11-u1-indian-vs-western-tailoring",
}


def claim(docs, doc_id, claim_id, *, statement=None, claim_type=None, support=None,
          scope=None, limitations=(), uncertainty=None):
    target = next(c for c in docs[doc_id].get("claims", []) if c["claim_id"] == claim_id)
    if statement is not None:
        target["statement"] = statement
    if claim_type is not None:
        target["claim_type"] = claim_type
    if support is not None:
        target["support"] = support
    if scope is not None:
        target.setdefault("applicability", {})["scope"] = scope
    if limitations:
        current = target.setdefault("limitations", [])
        for item in limitations:
            if item not in current:
                current.append(item)
    if uncertainty is not None:
        target["uncertainty"] = uncertainty


base, dev, merged, _, base_ids = dk.merged(KNOWLEDGE_ROOT)
by_id = {d["doc_id"]: copy.deepcopy(d) for d in merged}
selected = {}

# Narrow or label the source-checked authoritative records.
claim(by_id, "rule-hair-crown-side-volume", "hair-crown-side-volume", support="unknown",
      scope="Unverified styling tendency describing only visible hair silhouette; no face-shape prescription.",
      limitations=("The cited BharatSkills page was inaccessible during R9Q-B; do not use this claim as a verified suitability rule.",),
      uncertainty="Source passage could not be inspected; perceptual effect remains unverified.")
claim(by_id, "rule-hair-face-framing-layer-endpoint", "hair-face-framing-layer-endpoint",
      statement="In the cited dry razor face-framing technique, the stylist over-directs each section toward the opposite cheekbone and continues the guide to the temple.",
      support="supported", scope="Construction sequence for the specific Sam Villa dry razor face-framing technique.",
      limitations=("This describes a cutting method, not a preferred endpoint or face-shape suitability result.",),
      uncertainty="The cited page does not establish a universal finished endpoint after release.")
by_id["rule-hair-face-framing-layer-endpoint"]["payload"]["effect"] = "For the cited dry razor technique, over-direct each section toward the opposite cheekbone and continue the cutting guide to the temple; this is a construction sequence, not a face-shape prescription."
by_id["rule-hair-face-framing-layer-endpoint"]["payload"]["when"] = {"technique": "Sam Villa dry razor face-framing sequence", "comparison": "Follow the same cutting guide through sections to the temple."}
claim(by_id, "rule-hairstyle-braid-extension-care-and-takedown", "braid-extension-care-and-takedown",
      statement="Dermatology guidance warns that braids, extensions, buns and ponytails can cause traction alopecia when too tight; it recommends loosening styles, keeping braids shorter, and changing or removing a style when it causes pain or irritation.",
      support="supported", scope="General traction-risk and care guidance for tight braided or pulled hairstyles.",
      limitations=("This is general dermatology guidance, not an assessment of an individual's scalp or hair condition.",),
      uncertainty="Individual risk and suitable alternatives depend on the wearer's hair and scalp.")
by_id["rule-hairstyle-braid-extension-care-and-takedown"]["payload"]["effect"] = "Describe the cited dermatology precautions for traction: avoid repeated tight pulling, loosen braids, prefer shorter braids, and change a painful or irritating style."

claim(by_id, "rule-beard-edge-boundaries", "beard-edge-boundaries",
      statement="Wahl's trimming guide describes a centered neckline, a slight curve or angular corners as styling choices, and a clean cheek line from sideburn to moustache.",
      support="supported", scope="The cited Wahl trimming steps for neckline and cheek-line construction.",
      limitations=("The source does not establish a universally preferred edge, a tapered-transition effect, or an individual's achievable growth pattern.",),
      uncertainty="The finish depends on existing growth and personal preference.")
by_id["rule-beard-edge-boundaries"]["payload"]["effect"] = "Describe the cited neckline and cheek-line construction choices; do not infer a preferred boundary or face-shape correction."
claim(by_id, "rule-beard-volume-placement", "beard-volume-placement",
      statement="Beardbrand's round-face example recommends shorter sides and more length at the chin; treat this as one editorial styling suggestion, not a universal suitability or growth rule.",
      support="limited", scope="One commercial guide's round-face styling example.",
      limitations=("The citation does not establish beard density, growth, feasibility, or an objectively best style for an individual.",),
      uncertainty="Actual coverage and the wearer's preference are unknown until confirmed.")
by_id["rule-beard-volume-placement"]["payload"]["effect"] = "One cited guide presents shorter sides with more chin length as an optional round-face styling example; no individual suitability or growth result is established."

for doc_id, claim_id, statement in (
    ("rel-color-black-contrasts-with-cream", "draft-ke8-u1-palette-high-contrast-black-cream",
     "Black and cream are used here as an example of light-dark contrast; exact contrast depends on the garment shades and their area and placement."),
    ("rel-color-burgundy-pairs-with-blush", "draft-ke8-u1-palette-analogous-burgundy-blush",
     "Burgundy and blush may be treated as an analogous red-pink pairing for the shades selected; the color names alone do not fix their hue coordinates."),
):
    claim(by_id, doc_id, claim_id, statement=statement, claim_type="styling_tendency", support="limited",
          scope="General palette heuristic; not personal color suitability.",
          limitations=("The cited source explains general color relationships, not apparel-specific or customer-specific suitability.",),
          uncertainty="Exact shade, finish, lighting, balance and personal preference can change the result.")

claim(by_id, "term-fitted-top", "draft-ke9a-u1-fitted-top",
      statement="For close-fitting pattern blocks, fabric stretch and recovery are relevant design considerations; those fabric characteristics alone do not determine a wearer's fit.",
      support="supported", scope="Pattern-cutting decisions for close-fitting garments and stretch fabrics.",
      limitations=("The cited textile chapter does not establish body-measurement fit or predict customer comfort.",),
      uncertainty="Actual fit also depends on garment pattern, dimensions, fabric behavior and wearer feedback.")
claim(by_id, "term-coat", "draft-ke9a-u1-coat",
      statement="The cited pattern-cutting guidance treats fabric weight and drape as characteristics relevant to a garment's visual form.",
      support="supported", scope="Fabric characteristics used in pattern cutting and visual garment-form decisions.",
      limitations=("Weight and drape do not establish warmth, comfort or suitability for an individual.",),
      uncertainty="The cited source does not establish a general comfort outcome from cloth weight.")

# Keep the weakly sourced historical relationship draft-only and explicitly unknown.
claim(by_id, "rel-ke9b-u1-huarache-is-a-sandal", "draft-ke9b-u1-huarache-is-a-sandal",
      support="unknown", scope="Unverified historical and footwear classification statement from the cited page.",
      limitations=("The cited page itself requests additional citations; do not treat the historical origin as settled.",),
      uncertainty="Independent specialist or primary evidence has not been established.")

# The only checked source for this composite rule supports the baseball-cap clause.
by_id["rule-ke9c-u1-headwear-crown-brim"]["payload"]["effect"] = "A baseball cap has a rounded crown and stiff front bill. Other headwear geometry is not established by this rule's cited source."
claim(by_id, "rule-ke9c-u1-headwear-crown-brim", "draft-ke9c-u1-rule-ke9c-u1-headwear-crown-brim",
      statement="A baseball cap has a rounded crown and a stiff bill projecting in front.", support="supported",
      scope="Baseball-cap construction only.",
      limitations=("The cited source does not support geometry for the other headwear types formerly listed in this composite claim.",),
      uncertainty="No other headwear construction is verified by this claim.")

# Internal-only outfit and aesthetic examples remain conditional heuristics.
claim(by_id, "rel-ke10-u1-athleisure-contrasts-casual", "draft-ke10-u1-athleisure-contrasts-casual",
      statement="Some athleisure looks combine technical knit separates and athletic sneakers; these are examples, not required elements, and athleisure can overlap with casual dress.",
      claim_type="styling_tendency", support="limited", scope="Illustrative outfit comparison only.",
      limitations=("Internal synthesis only; not an externally verified or exhaustive definition.",),
      uncertainty="Item construction and the wearer's use of the label can vary.")
claim(by_id, "rel-ke10-u1-casual-to-smart-casual", "draft-ke10-u1-casual-to-smart-casual",
      statement="Adding a structured blazer and polished shoes can make an Oxford-and-chinos outfit read more formal, but does not guarantee a smart-casual dress-code match.",
      claim_type="conditional_compatibility", support="limited", scope="Optional styling heuristic for the named outfit example.",
      limitations=("Internal synthesis only; venue, employer, region and event dress code take precedence.",),
      uncertainty="The exact items and occasion requirements are unknown.")
claim(by_id, "rel-ke10-u1-office-contrasts-formal", "draft-ke10-u1-office-contrasts-formal",
      statement="Do not infer black-tie attire from office clothing or from a wedding occasion; use black-tie guidance only when the invitation states that dress code.",
      claim_type="practical_guidance", support="limited", scope="Event dress-code handling; explicit invitation wording controls.",
      limitations=("Internal safety heuristic only; this record does not cite an independent dress-code authority.",),
      uncertainty="Local norms and invitation wording can vary.")
claim(by_id, "rel-ke11-u1-heritage-contemporary", "draft-ke11-u1-heritage-contemporary",
      statement="Heritage and contemporary tailoring can be contrasted as styling directions using specific garment structure, cut and fabric examples; the labels are not mutually exclusive or universal categories.",
      claim_type="aesthetic_interpretation", support="limited", scope="Optional comparison of the named aesthetic labels.",
      limitations=("Internal synthesis only; no independent source establishes a universal heritage/contemporary distinction.",),
      uncertainty="Meaning depends on garment, region, wearer and context.")
claim(by_id, "rel-ke11-u1-smart-casual-tailoring", "draft-ke11-u1-smart-casual-tailoring",
      statement="Smart-casual and contemporary-tailoring looks can share tailored separates; their formality is contextual rather than a fixed universal boundary.",
      claim_type="aesthetic_interpretation", support="limited", scope="Optional comparison of the named style labels.",
      limitations=("Internal synthesis only; no universal formality ceiling is established.",),
      uncertainty="The host, venue, local convention and user's intended meaning can change the classification.")

claim(by_id, "rel-ke12-u1-interview-specificity", "draft-ke12-u1-interview-specificity",
      statement="For an interview, ask about the role and employer dress code rather than assuming a universal level of formality.",
      claim_type="practical_guidance", support="limited", scope="Prompt to request interview-specific context.",
      limitations=("Internal heuristic only; do not infer employer requirements from the interview label.",),
      uncertainty="Role, employer, venue and local norms are not known until supplied.")
claim(by_id, "rel-ke12-u1-rainy-commute", "draft-ke12-u1-rainy-commute",
      statement="For a rainy commute, consider water-resistant items only when current conditions and item specifications support that choice; this does not establish footwear grip or safety.",
      claim_type="conditional_compatibility", support="limited", scope="Practical outfit prompt conditional on current weather and verified item properties.",
      limitations=("Internal heuristic only; no waterproofing, traction or safety guarantee.",),
      uncertainty="Weather severity, route and product specifications are unknown.")
claim(by_id, "rel-ke12-u1-wedding-black-tie", "draft-ke12-u1-wedding-black-tie",
      statement="Apply black-tie wedding guidance only when the invitation explicitly states black tie; a wedding alone does not establish that dress code.",
      claim_type="practical_guidance", support="limited", scope="Wedding outfit selection controlled by explicit invitation wording.",
      limitations=("Internal heuristic only; regional and host requirements vary.",),
      uncertainty="The actual invitation and venue requirements must be checked.")

for doc_id, claim_ids in (
    ("rule-k14-trend-evidence-eligibility", ["two-eligibility-questions-are-separate"]),
    ("rule-k14-trend-fundamentals", ["trend-is-assessment-over-observations", "popularity-growth-momentum-distinct"]),
):
    for claim_id in claim_ids:
        claim(by_id, doc_id, claim_id, support="limited",
              limitations=("Internal methodology/governance rule only; it is not independent evidence of a current fashion trend.",),
              uncertainty="No current trend observations were verified in this correction batch.")

changed = {
    "rule-hair-crown-side-volume", "rule-hair-face-framing-layer-endpoint",
    "rule-hairstyle-braid-extension-care-and-takedown", "rule-beard-edge-boundaries",
    "rule-beard-volume-placement", "rel-color-black-contrasts-with-cream",
    "rel-color-burgundy-pairs-with-blush", "term-fitted-top", "term-coat",
    "rel-ke9b-u1-huarache-is-a-sandal", "rule-ke9c-u1-headwear-crown-brim",
    "rel-ke10-u1-athleisure-contrasts-casual", "rel-ke10-u1-casual-to-smart-casual",
    "rel-ke10-u1-office-contrasts-formal", "rel-ke11-u1-heritage-contemporary",
    "rel-ke11-u1-smart-casual-tailoring", "rel-ke12-u1-interview-specificity",
    "rel-ke12-u1-rainy-commute", "rel-ke12-u1-wedding-black-tie",
    "rule-k14-trend-evidence-eligibility", "rule-k14-trend-fundamentals",
}
for doc in merged:
    refs = doc.get("payload", {}).get("profile", {}).get("claim_references", [])
    if any(ref["doc_id"] in changed for ref in refs):
        changed.add(doc["doc_id"])

batch_docs = {}
for batch in dk.overlay_batches(KNOWLEDGE_ROOT):
    if batch["batch_id"] in REPLACED_BATCHES:
        for doc in batch["docs"]:
            if doc["doc_id"] not in HELD_DOCS:
                batch_docs[doc["doc_id"]] = copy.deepcopy(by_id[doc["doc_id"]])
for doc_id in changed:
    if doc_id in batch_docs:
        batch_docs[doc_id]["version"] += 1
        batch_docs[doc_id]["provenance"]["source"] += "; R9Q-C scoped source verification"

base_corrections = {}
for doc_id in changed:
    if doc_id not in batch_docs:
        doc = copy.deepcopy(by_id[doc_id])
        doc["version"] += 1
        doc["provenance"]["source"] += "; R9Q-C scoped source verification"
        base_corrections[doc_id] = doc

for doc in [*batch_docs.values(), *base_corrections.values()]:
    for ref in doc.get("payload", {}).get("profile", {}).get("claim_references", []):
        if ref["doc_id"] in changed:
            ref["revision"] = by_id[ref["doc_id"]]["version"] + 1

records = {**batch_docs, **base_corrections}
assert len(records) == len(batch_docs) + len(base_corrections)
assert all(doc["status"] == "draft" for doc in records.values())
for doc in records.values():
    errors = corpus.validate_document(doc)
    if errors:
        raise ValueError(f"invalid correction {doc['doc_id']}: {errors}")
remaining = [d for d in merged if d["doc_id"] not in HELD_DOCS and d["doc_id"] not in base_corrections]
remaining = [copy.deepcopy(d) for d in remaining if d["doc_id"] not in batch_docs]
remaining.extend(records.values())
corpus.build_index(remaining)

batch_rows = []
for doc in records.values():
    if doc["doc_id"] not in changed:
        continue
    if doc["doc_type"] == "term":
        sheet = {"hair": "02_Hairstyles", "grooming": "03_Beard_Grooming", "color": "04_Colors_Palettes", "garment": "05_Garments"}[doc["entity_kind"]]
        domain = {"hair": "KE6", "grooming": "KE7", "color": "KE8", "garment": "KE9A"}[doc["entity_kind"]]
    elif doc["doc_type"] == "rule":
        domain = {"hair": "KE6", "grooming": "KE7", "color": "KE8", "garment": "KE9A", "footwear": "KE9B", "accessory": "KE9C", "outfit": "KE10", "aesthetic": "KE11", "occasion": "KE12", "trend": "KE13"}[doc["entity_kind"]]
        sheet = "13_Rules"
    else:
        domain = {"color": "KE8", "footwear": "KE9B", "accessory": "KE9C", "outfit": "KE10", "aesthetic": "KE11", "occasion": "KE12"}[doc["entity_kind"]]
        sheet = "14_Relationships"
    batch_rows.append(gg.Scope(domain, sheet, gg.OPERATIONAL_RECORD_CLASS[doc["doc_type"]], "update", doc["doc_type"], doc["entity_kind"], doc["doc_id"]))

# Exact document scopes, including two explicit hold removals, are bound into the local GG3 staged commit.
for doc_id in HELD_DOCS:
    old = by_id[doc_id]
    kind = old["entity_kind"]
    domain = {"accessory": "KE9C", "aesthetic": "KE11"}[kind]
    batch_rows.append(gg.Scope(domain, "14_Relationships", "relationship", "update", "relationship", kind, doc_id))
now = datetime.now(timezone.utc)
temp_root = (Path(gettempdir()) / "fansivibe_r9qc_g2_stage").resolve()
grant = gg.FixtureGrant(
    registry_id="R9Q-C", registry_revision=1, grant_id="R9Q-C-targeted-corrections", grant_revision=1,
    decision_ref="R9Q-C", authority="dev-steward", operator="r9q-c-correction", base_digest=BASE_DIGEST,
    root=str(temp_root), valid_from=now - timedelta(minutes=1), valid_until=now + timedelta(hours=2),
    revocation_ref="R9Q-C-close", scopes=tuple(batch_rows), allocations=(), format="gg3.2-fixture-registry/1")
authority = gg.FixtureAuthority("R9Q-C", "dev-steward", "r9q-c-correction", temp_root, grant,
                                registry_binding="R9Q-C-exact-record-scopes")
authority.verify(BASE_DIGEST)

files = {"report.json": gg.encode({
    "format": "r9q-correction-report/1", "decision_ref": "R9Q-C",
    "base_binding": {"manifest_digest": BASE_DIGEST},
    "correction_record_ids": sorted(changed), "held_record_ids": sorted(HELD_DOCS),
    "replaced_batch_ids": list(REPLACED_BATCHES), "all_records_draft": True,
    "publication_or_customer_activation": False,
})}
files.update({f"records/{doc_id}.json": gg.encode(doc) for doc_id, doc in sorted(records.items())})
plan_id = hashlib.sha256(b"R9Q-C\0" + b"\n".join(files[k] for k in sorted(files))).hexdigest()
staged = gg.commit_fixture(authority, BASE_DIGEST, plan_id, files)
print(json.dumps({"plan_id": plan_id, "path": staged["path"], "batch_records": len(records),
                  "changed_records": len(changed), "held_records": sorted(HELD_DOCS),
                  "replaced_batches": list(REPLACED_BATCHES), "base_corrections": sorted(base_corrections),
                  "all_draft": True}, indent=2))
