"""Prepare one bounded, source-backed KE8 update batch."""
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
    ("CIE-PERCEIVED", "CIE e-ILV 17-22-040: perceived colour", "International Commission on Illumination", "https://www.cie.co.at/eilvterm/17-22-040", "Definition and Notes 1–2: hue, lightness/brightness, colourfulness/saturation/chroma; appearance depends on stimulus spectrum, area, surround and observer adaptation/experience."),
    ("ACT-COLOR", "ACT Color Measurement & Communication: Voluntary Guidelines & Glossary", "Association for Contract Textiles", "https://www.contracttextiles.org/wp-content/uploads/2022/08/act_wp_color_white_paper.pdf", "Glossary, page 8, lines 221–241: metamerism, reference/primary light source, light-dark value, and visual color evaluation."),
    ("ADOBE-WHEEL", "Colour Wheel Combinations", "Adobe", "https://www.adobe.com/uk/creativecloud/design/discover/color-wheel.html", "Sections ‘Complementary colours’ and ‘How to use the colour wheel for your project’, lines 149–159 and 407–420: wheel relationships and use as a design tool; examples are not clothing suitability rules."),
    ("PERRETT-2021", "Clothing Aesthetics: Consistent Colour Choices to Match Fair and Tanned Skin Tones", "Perrett & Sprengelmeyer, i-Perception (2021)", "https://journals.sagepub.com/doi/10.1177/20416695211053361", "Sections ‘Tests of Stylists’ Colour Recommendations’ and ‘Colour Spaces’, lines 69–81: small, specific simulated-face experiments; seasonal-category evidence was described as untested for public agreement."),
]
updates = [
    ("rule-color-relationships-and-combinations", "Hue-wheel relationships such as analogous and complementary describe geometric relationships in a selected color model and can help generate palette options. They do not establish that a clothing combination is universally harmonious or personally suitable; evaluate actual shades, contrast, context and customer preference separately.", ["ADOBE-WHEEL"]),
    ("rule-color-relationships-and-combinations", "A neutral or lower-chroma base with a more saturated accent is one possible composition strategy. The balance is a styling choice: color-wheel relationships do not prescribe a fixed base/accent ratio or make the accent suitable for every wearer.", ["ADOBE-WHEEL"]),
    ("rule-color-material-finish-lighting", "Perceived color can vary with the stimulus spectrum, surrounding colors, viewing area and observer adaptation. Physical fabric samples that appear matched under one illuminant can differ under another; compare garments in the lighting where they will be worn when exact coordination matters.", ["CIE-PERCEIVED", "ACT-COLOR"]),
    ("rule-color-identity-and-fundamentals", "Hue, lightness/value and saturation/chroma are distinct ways to describe color appearance. A qualitative garment name or ordinary photograph does not supply calibrated values, and color-wheel relations based on a chosen model should not be treated as measured properties of that garment.", ["CIE-PERCEIVED", "ADOBE-WHEEL"]),
    ("rule-color-personal-harmony", "Published clothing-color preference experiments used limited simulated face sets and do not establish universal seasonal categories or a reliable individual suitability rule. When the customer’s appearance information or observation conditions are incomplete, keep complexion-based suitability unknown and offer preference-led or general coordination guidance.", ["PERRETT-2021", "CIE-PERCEIVED"]),
]

template = ROOT / "docs/validation/knowledge_expansion/ke5/batch03/R9E1B_FACE_GROOMING_BATCH.xlsx"
wb = load_workbook(template)
for sheet in wb:
    if sheet.title[:2].isdigit() and sheet.max_row > 1:
        sheet.delete_rows(2, sheet.max_row - 1)

def append(sheet, values):
    headers = [cell.value for cell in wb[sheet][1]]
    wb[sheet].append([values.get(name) for name in headers])

scopes, claims, claim_inv = [], [], []
for n, doc_id in enumerate(dict.fromkeys(u[0] for u in updates), 1):
    assert doc_id in base and doc_id not in overlay_ids
    doc = base[doc_id]
    additions = [u[1] for u in updates if u[0] == doc_id]
    append("13_Rules", dict(collection_record_id=f"R9E1BD-{n:02d}", operation="update",
        existing_canonical_id=doc_id, record_type="rule", domain="KE8", existing_version=doc["version"],
        collection_status="collected", validation_status="not-run",
        effect_finding=doc["payload"]["effect"] + "\n\nSource-scoped additions: " + " ".join(additions)))
    scopes.append(dict(domain="KE8", sheet="13_Rules", record_class="rule", operation="update",
        doc_type="rule", entity_kind="color", doc_id=doc_id))

for n, (doc_id, statement, source_ids) in enumerate(updates, 1):
    ref = f"r9e1bd-{n:02d}"
    evidence_ids = ["EV-R9E1BD-" + sid for sid in source_ids]
    claims.append(dict(collection_claim_ref=ref, target_doc_id=doc_id, claim_type="practical_guidance",
        statement=statement, support="limited", evidence_ids=";".join(evidence_ids),
        conditions="General color coordination guidance; apply only to the described observation and styling context.",
        limitations="No measured garment values, universal harmony, seasonal classification, complexion suitability, or fixed palette proportions are established.",
        uncertainty="Displayed or observed color varies with material, illuminant, surrounding colors, and observation conditions; personal preference and suitability remain distinct.",
        disposition="attach"))
    claim_inv.append(dict(doc_id=doc_id, claim_id="draft-" + ref, source_ids=source_ids, statement=statement))

for n, (sid, title, publisher, url, section) in enumerate(sources, 1):
    append("15_Evidence", dict(collection_record_id=f"R9E1BD-E{n:02d}", domain="KE8",
        evidence_id="EV-R9E1BD-" + sid, source_title=title, author_org=publisher,
        source_type="PROFESSIONAL", locator=url, accessed_section=section,
        notes_unresolved="Accessed 2026-12-26; bounded paraphrase with scope and limits recorded."))

for filename, rows in (("claims.csv", claims), ("scope.csv", scopes)):
    with (OUT / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
(OUT / "allocations.json").write_text("[]\n", encoding="utf-8")
(OUT / "evidence_inventory.json").write_text(json.dumps({"sources": sources, "claims": claim_inv}, indent=2) + "\n", encoding="utf-8")
path = OUT / "R9E1BD_COLOR_INTELLIGENCE.xlsx"
wb.save(path)
with ZipFile(path) as archive:
    parts = {name: archive.read(name) for name in archive.namelist()}
parts["xl/_rels/workbook.xml.rels"] = parts["xl/_rels/workbook.xml.rels"].replace(b'Target="/xl/worksheets/', b'Target="worksheets/')
with ZipFile(path, "w", ZIP_DEFLATED) as archive:
    for name, data in parts.items(): archive.writestr(name, data)
print(json.dumps({"updates": len(updates), "rules": len(scopes), "sources": len(sources), "workbook": str(path)}))
