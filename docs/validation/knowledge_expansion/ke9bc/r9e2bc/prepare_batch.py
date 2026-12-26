"""Prepare the bounded KE9B/KE9C sourced updates."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))
from scripts import dev_knowledge as dk

base, overlay, merged, _, _ = dk.merged(dk.DEFAULT_ROOT)
base_by = {doc["doc_id"]: doc for doc in base}
overlay_ids = {doc["doc_id"] for doc in overlay}
sources = [
    ("REI-BOOT", "How to Choose Hiking Boots and Shoes", "REI Expert Advice", "https://www.rei.com/learn/expert-advice/hiking-boots.html", "Types (44–54), uppers (204–213), outsoles (270–300), and fit (304–315): activity, terrain, load, materials, traction and personal fit are separate considerations. Hiking-specific; no general office-comfort or medical rule."),
    ("REI-PACK", "How to Size and Fit a Backpack", "REI Expert Advice", "https://www.rei.com/learn/expert-advice/backpacks-adjusting-fit.html", "Torso sizing and brand/model variation (39–50), hip size (52–59), adjustment (60–65), and representative-load/pressure-point checks (66–109). Backpacking-pack guidance only."),
    ("FTC-LEATHER", "Guides for Select Leather and Imitation Leather Products, 16 CFR Part 24", "U.S. Federal Trade Commission", "https://www.ftc.gov/legal-library/browse/rules/guides-select-leather-and-imitation-leather-products", "Sections 24.0–24.4 include bags, footwear and belts and bound claims about composition, waterproofing, wear and cleaning. Does not establish a particular item’s comfort or performance."),
    ("FTC-CARE", "Care Labeling of Textile Wearing Apparel and Certain Piece Goods, 16 CFR Part 423", "U.S. Federal Trade Commission", "https://www.ftc.gov/legal-library/browse/rules/care-labeling-textile-wearing-apparel-certain-piece-goods-text", "Sections 423.1–423.6: care is product-specific; 423.1(g) explicitly excludes footwear and head/hand coverings from textile wearing apparel."),
]
claims = [
    ("KE9B", "rule-k11-footwear", "Footwear fit is item- and wearer-specific: length, width, arch length, foot volume, intended socks and any orthotic can affect fit; a subtype or size label alone does not establish individual fit or comfort.", ["REI-BOOT"]),
    ("KE9B", "rule-k11-footwear", "For hiking use, footwear construction should be considered against route distance, terrain and carried load. These are activity-specific factors, not a general ranking of everyday footwear.", ["REI-BOOT"]),
    ("KE9B", "rule-k11-footwear", "Outsole lug pattern and construction can interact with terrain and surface conditions; a category name or style does not establish traction on a particular wet, icy or uneven surface.", ["REI-BOOT"]),
    ("KE9B", "rule-k11-footwear", "Footwear upper materials and membranes can trade weight, breathability, durability and water resistance; without item-level construction details, those properties remain unknown.", ["REI-BOOT", "FTC-LEATHER"]),
    ("KE9C", "rule-k11-accessories", "Backpack fit depends on the specific pack and wearer: torso length is a key sizing measure, size ranges vary by brand/model, and physical try-on is recommended when possible. Subtype or wearer height alone does not establish fit.", ["REI-PACK"]),
    ("KE9C", "rule-k11-accessories", "For a loaded backpack, fit and adjustment should be checked with the intended or representative load; strap adjustment and pressure-point comfort are individual and model-specific.", ["REI-PACK"]),
    ("KE9C", "rule-k11-accessories", "Claims about leather or simulated-leather composition and performance for bags, belts and footwear require item-specific support; material category alone does not establish durability, waterproofing or ease of cleaning.", ["FTC-LEATHER"]),
    ("KE9C", "rule-k11-accessories", "Textile-apparel care instructions apply to covered apparel items, while the FTC care-label rule explicitly excludes footwear and head/hand coverings. Do not transfer apparel-care guidance to another accessory without its product-specific instructions.", ["FTC-CARE"]),
]
template = ROOT / "docs/validation/knowledge_expansion/ke5/batch03/R9E1B_FACE_GROOMING_BATCH.xlsx"
claim_rows = []
for i, (domain, target, statement, source_ids) in enumerate(claims, 1):
    claim_rows.append(dict(collection_claim_ref=f"r9e2bc-{i:02d}", target_doc_id=target, claim_type="practical_guidance", statement=statement, support="limited", evidence_ids=";".join(f"EV-R9E2BC-{source_id}" for source_id in source_ids), conditions="Apply only to the stated product/use context and matching inputs.", limitations="Category knowledge does not establish individual specifications, fit, comfort, safety, performance or care instructions.", uncertainty="Model, construction, wearer measurements, load, activity and environment vary; ask or inspect when missing.", disposition="attach"))
scopes = []
for domain, doc_id, entity_kind in (("KE9B", "rule-k11-footwear", "footwear"), ("KE9C", "rule-k11-accessories", "accessory")):
    doc = base_by[doc_id]
    assert doc_id not in overlay_ids and doc["entity_kind"] == entity_kind
    scopes.append(dict(domain=domain, sheet="13_Rules", record_class="rule", operation="update", doc_type="rule", entity_kind=entity_kind, doc_id=doc_id))
for filename, rows in (("claims.csv", claim_rows), ("scope.csv", scopes)):
    with (OUT / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
for domain, filename in (("KE9B", "claims-footwear.csv"), ("KE9C", "claims-accessory.csv")):
    rows = [row for row, claim in zip(claim_rows, claims) if claim[0] == domain]
    with (OUT / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
for domain, filename in (("KE9B", "scope-footwear.csv"), ("KE9C", "scope-accessory.csv")):
    rows = [row for row in scopes if row["domain"] == domain]
    with (OUT / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
(OUT / "allocations.json").write_text("[]\n", encoding="utf-8")
(OUT / "evidence_inventory.json").write_text(json.dumps({"sources": sources, "claims": claims}, indent=2) + "\n", encoding="utf-8")
for domain, doc_id, suffix in (("KE9B", "rule-k11-footwear", "FOOTWEAR"), ("KE9C", "rule-k11-accessories", "ACCESSORY")):
    wb = load_workbook(template)
    for sheet in wb:
        if sheet.title[:2].isdigit() and sheet.max_row > 1:
            sheet.delete_rows(2, sheet.max_row - 1)
    def append(sheet_name, row):
        headers = [cell.value for cell in wb[sheet_name][1]]
        wb[sheet_name].append([row.get(name) for name in headers])
    doc = base_by[doc_id]
    additions = " ".join(statement for d, target, statement, _ in claims if d == domain)
    append("13_Rules", dict(collection_record_id=f"R9E2BC-{domain}", operation="update", existing_canonical_id=doc_id, record_type="rule", domain=domain, existing_version=doc["version"], collection_status="collected", validation_status="not-run", effect=doc["payload"]["effect"] + "\n\nSource-scoped additions: " + additions))
    source_ids = {sid for d, target, _, ids in claims if d == domain for sid in ids}
    for sid, title, publisher, url, section in sources:
        if sid not in source_ids:
            continue
        append("15_Evidence", dict(collection_record_id=f"R9E2BC-E-{sid}", domain=domain, evidence_id=f"EV-R9E2BC-{sid}", source_title=title, author_org=publisher, source_type="PROFESSIONAL", locator=url, accessed_section=section, notes_unresolved="Accessed 2026-12-26; bounded paraphrase and limitations recorded."))
    path = OUT / f"R9E2BC_{suffix}.xlsx"
    wb.save(path)
    with ZipFile(path) as archive:
        parts = {name: archive.read(name) for name in archive.namelist()}
    parts["xl/_rels/workbook.xml.rels"] = parts["xl/_rels/workbook.xml.rels"].replace(b'Target="/xl/worksheets/', b'Target="worksheets/')
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for name, data in parts.items(): archive.writestr(name, data)
print(json.dumps({"base": len(base), "overlay": len(overlay), "merged": len(merged), "claims": len(claim_rows), "sources": len(sources)}))
