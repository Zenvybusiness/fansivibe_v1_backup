"""Prepare one bounded evidence-backed KE9A batch without new identities."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))
from scripts import dev_knowledge as dk

base_docs, overlay_docs, _merged, index, _base_ids = dk.merged(dk.DEFAULT_ROOT)
base = {d["doc_id"]: d for d in base_docs}
overlay_ids = {d["doc_id"] for d in overlay_docs}

sources = [
    ("NMSU-FIT", "Pattern Alteration 1, Guide C-228", "New Mexico State University Cooperative Extension", "https://pubs.nmsu.edu/_c/C228/index.html", "Sections on ease, fit and alteration, lines 21–35, 65–75: fit/ease depends on design, fabric and preference; compare measurements and pin-fit; retain ease for comfort. The examples are pattern-construction guidance and not a universal body prescription."),
    ("RMCAD-FABRIC", "Fabric Science for Designers: Drape, Hand, and Stretch Explained", "Rocky Mountain College of Art + Design", "https://www.rmcad.edu/blog/fabric-science-for-designers-drape-hand-and-stretch-explained/", "Sections ‘How Do Weaves and Knits Differ?’, ‘What Is GSM?’, and ‘How Do Stretch and Recovery Work?’, lines 532–570 and 594–609: construction and weight affect behavior; GSM alone does not determine performance; stretch and recovery are distinct."),
    ("REI-LAYER", "Layering Basics", "REI Expert Advice", "https://www.rei.com/learn/expert-advice/layering-basics.html", "Layer roles and weather/activity caveat, lines 30–42; warm-weather moisture guidance, lines 65–70; shell/midlayer behavior, lines 74–105. These are outdoor examples, not universal office or comfort claims."),
    ("FTC-CARE", "Care Labeling of Textile Wearing Apparel & Certain Piece Goods", "U.S. Federal Trade Commission", "https://www.ftc.gov/legal-library/browse/rules/care-labeling-textile-wearing-apparel-certain-piece-goods-text", "16 CFR 423.2–423.6, lines 27–45: care terms must accurately describe regular care and covered apparel must carry regular-care instructions. This supports following the individual product label, not inferring care from a broad category."),
]

claims_spec = [
    ("rule-construction-and-anatomy", "For activity-specific outdoor layering, base, insulating and shell layers serve different moisture, warmth and weather-protection roles. Layer thickness and room must be checked together; this is conditional on activity and weather, not a universal outfit formula.", ["REI-LAYER"]),
    ("rule-construction-and-anatomy", "A static appearance does not establish movement comfort. When movement is a stated requirement, check the actual garment while reaching, bending, sitting or walking as relevant; missing stretch, dimensions or wearer feedback remains unknown.", ["NMSU-FIT", "RMCAD-FABRIC"]),
    ("rule-evidence-confidence-and-limitations", "Use the care instructions attached to the individual garment for its regular care. Do not infer wash, drying or cleaning requirements from a category or fiber label alone; when the product label is missing, request it or keep care guidance conditional.", ["FTC-CARE"]),
    ("rule-evidence-confidence-and-limitations", "Body measurements, garment measurements and a size label are distinct evidence. Compare corresponding measurement points and the intended ease; a generic garment category does not establish finished-garment dimensions or individual fit.", ["NMSU-FIT"]),
    ("rule-garment-identity-and-taxonomy", "A garment category identifies a type, not a particular product specification. T-shirt knit structure and chinos fabric composition, stretch, weight and finished measurements can vary; use item-level specifications before a candidate-specific claim.", ["RMCAD-FABRIC", "NMSU-FIT"]),
    ("rule-visual-effects-and-appearance", "Fabric structure, weight, drape and stretch can affect a garment’s silhouette and movement; weight alone is not a complete performance description. Use product-level properties or observation before claiming a particular item will provide a desired shape or feel.", ["RMCAD-FABRIC"]),
    ("rule-visual-effects-and-appearance", "Jersey, rib and interlock knits can differ in surface, stability and elasticity. The T-shirt identity alone does not establish a specific item’s stretch, recovery, warmth or drape.", ["RMCAD-FABRIC"]),
    ("rule-garment-identity-and-taxonomy", "Chinos is a garment identity and does not establish a specific product’s fiber blend, stretch, weight, finished measurements or comfort. Confirm item-level construction and measurements before personalized fit or hot-weather guidance.", ["NMSU-FIT", "RMCAD-FABRIC"]),
]

template = ROOT / "docs/validation/knowledge_expansion/ke5/batch03/R9E1B_FACE_GROOMING_BATCH.xlsx"
wb = load_workbook(template)
for sheet in wb:
    if sheet.title[:2].isdigit() and sheet.max_row > 1:
        sheet.delete_rows(2, sheet.max_row - 1)

def append(sheet, values):
    headers = [cell.value for cell in wb[sheet][1]]
    wb[sheet].append([values.get(name) for name in headers])

scopes = []
for n, doc_id in enumerate(dict.fromkeys(doc for doc, *_ in claims_spec), 1):
    assert doc_id in base and doc_id not in overlay_ids
    doc = base[doc_id]
    payload = doc["payload"]
    additions = [claim for target, claim, _ in claims_spec if target == doc_id]
    append("13_Rules", {"collection_record_id": f"R9E2A-{n:02d}", "operation": "update",
        "existing_canonical_id": doc_id, "record_type": "rule", "domain": "KE9A",
        "existing_version": doc["version"], "collection_status": "collected", "validation_status": "not-run",
        "effect_finding": payload["effect"] + "\n\nSource-scoped additions: " + " ".join(additions)})
    rec_class, sheet, dtype, ekind = "rule", "13_Rules", "rule", doc.get("entity_kind") or "garment"
    scopes.append(dict(domain="KE9A", sheet=sheet, record_class=rec_class, operation="update",
        doc_type=dtype, entity_kind=ekind, doc_id=doc_id))

claims = []
for n, (doc_id, statement, source_ids) in enumerate(claims_spec, 1):
    ref = f"r9e2a-{n:02d}"
    claims.append(dict(collection_claim_ref=ref, target_doc_id=doc_id, claim_type="practical_guidance",
        statement=statement, support="limited", evidence_ids=";".join("EV-R9E2A-" + sid for sid in source_ids),
        conditions="Apply only to the stated garment or activity context and only when relevant item/customer inputs are present.",
        limitations="Category-level knowledge does not establish an individual product’s fabric, measurements, fit, comfort, climate performance or care label.",
        uncertainty="Construction, product specifications, body measurements, wearer preferences and conditions may vary; ask or inspect when missing.",
        disposition="attach"))

for n, (sid, title, publisher, url, section) in enumerate(sources, 1):
    append("15_Evidence", dict(collection_record_id=f"R9E2A-E{n:02d}", domain="KE9A",
        evidence_id="EV-R9E2A-" + sid, source_title=title, author_org=publisher,
        source_type="PROFESSIONAL", locator=url, accessed_section=section,
        notes_unresolved="Accessed 2026-12-26; bounded paraphrase; source type and claim limits are recorded."))

for filename, rows in (("claims.csv", claims), ("scope.csv", scopes)):
    with (OUT / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
(OUT / "allocations.json").write_text("[]\n", encoding="utf-8")
(OUT / "evidence_inventory.json").write_text(json.dumps({"sources": sources, "claims": claims_spec}, indent=2) + "\n", encoding="utf-8")
path = OUT / "R9E2A_GARMENT_INTELLIGENCE.xlsx"
wb.save(path)
with ZipFile(path) as archive:
    parts = {name: archive.read(name) for name in archive.namelist()}
parts["xl/_rels/workbook.xml.rels"] = parts["xl/_rels/workbook.xml.rels"].replace(b'Target="/xl/worksheets/', b'Target="worksheets/')
with ZipFile(path, "w", ZIP_DEFLATED) as archive:
    for name, data in parts.items(): archive.writestr(name, data)
print(json.dumps({"updates": len(scopes), "claims": len(claims), "sources": len(sources), "workbook": str(path)}))
