"""Prepare a bounded KE7 evidence batch from the prior verified base snapshot."""
import csv
import json
from pathlib import Path
from tempfile import gettempdir
from zipfile import ZipFile, ZIP_DEFLATED
import sys

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))
from scripts import dev_knowledge as dk

base_docs, overlay_docs, _docs, _index, _base_ids = dk.merged(dk.DEFAULT_ROOT)
base = {d["doc_id"]: d for d in base_docs}
overlay_ids = {d["doc_id"] for d in overlay_docs}

sources = [
    ("AAD-PATCHY", "DIY treatment for 5 common beard problems", "American Academy of Dermatology", "https://www.aad.org/public/everyday-care/skin-care-secrets/face/diy-treatment-common-beard-problems", "Sparse or patchy hair growth, lines 244-250; Ingrown hairs, lines 226-243"),
    ("AAD-BEARD", "A dermatologist's top tips for a healthy beard", "American Academy of Dermatology", "https://www.aad.org/public/everyday-care/skin-care-secrets/face/healthy-beard", "Daily washing, moisturizer, product application, and trimming guidance, lines 199-251"),
    ("MH-NECK", "How to Trim a Beard Neckline 2022 - Beard and Cheek Line Tutorial", "Men's Health; barber and stylist interviews", "https://www.menshealth.com/grooming/a35367652/beard-neckline-tutorial/", "Different practitioner approaches and neckline/cheek edge choices, lines 490-500"),
]
updates = [
    ("grooming-beard-construction", "rule-grooming-beard-construction", ["grooming-full-beard", "grooming-short-boxed-beard"], ["AAD-PATCHY"], "When a customer reports sparse or patchy regions, discuss whether the requested outline can leave those areas short or clear, or whether nearby longer hair can be arranged over them. This is an appearance option, not proof that a named style is feasible, that sparse regions will fill in, or that growth capability can be predicted."),
    ("grooming-beard-construction", "rule-grooming-beard-construction", ["grooming-full-beard", "grooming-short-boxed-beard"], ["MH-NECK"], "Cheek and neckline placement varies with the requested outline and practitioner technique. Confirm the customer's intended edge before cutting; a cited landmark method is an example, not a universal line or face-shape suitability rule."),
    ("grooming-maintenance-routine", "rule-grooming-maintenance-routine", ["grooming-full-beard", "grooming-stubble", "grooming-short-boxed-beard"], ["AAD-BEARD"], "AAD dermatologist guidance recommends washing the face and beard daily with a gentle cleanser suited to skin type, rinsing well, and moisturizing the skin and retained hair. Conditioner or beard oil is applied sparingly and selected for reported skin needs; this does not establish a fixed routine duration or require a particular product."),
    ("grooming-maintenance-routine", "rule-grooming-maintenance-routine", ["grooming-stubble", "grooming-short-boxed-beard"], ["AAD-PATCHY", "AAD-BEARD"], "For a close shave or edge cleanup, AAD advises shaving with hair growth direction, avoiding skin tension and pressure, rinsing residue, and moisturizing. This is a conditional care precaution, not evidence that this customer has ingrown hairs or a skin condition."),
]

wb = load_workbook(ROOT / "docs/validation/knowledge_expansion/ke5/batch03/R9E1B_FACE_GROOMING_BATCH.xlsx")
for sheet in wb:
    if sheet.title[:2].isdigit() and sheet.max_row > 1:
        sheet.delete_rows(2, sheet.max_row - 1)

def append(sheet, values):
    headers = [cell.value for cell in wb[sheet][1]]
    wb[sheet].append([values.get(name) for name in headers])

claims, scopes, inventory = [], [], []
for n, doc_id in enumerate(dict.fromkeys(update[1] for update in updates), 1):
    assert doc_id in base and doc_id not in overlay_ids
    doc = base[doc_id]
    additions = [update[4] for update in updates if update[1] == doc_id]
    append("13_Rules", dict(collection_record_id=f"R9E1BC-{n:02d}", operation="update",
        existing_canonical_id=doc_id, record_type="rule", domain="KE7", existing_version=doc["version"],
        collection_status="collected", validation_status="not-run",
        effect_finding=doc["payload"]["effect"] + "\n\nSource-scoped practical additions: " + " ".join(additions)))
    if not any(scope["doc_id"] == doc_id for scope in scopes):
        scopes.append(dict(domain="KE7", sheet="13_Rules", record_class="rule", operation="update",
            doc_type="rule", entity_kind="grooming", doc_id=doc_id))

for n, (suffix, doc_id, targets, source_ids, statement) in enumerate(updates, 1):
    claim_id = f"draft-r9e1bc-{n:02d}"
    claims.append(dict(collection_claim_ref=claim_id, target_doc_id=doc_id,
        claim_type="practical_guidance", statement=statement, support="limited",
        evidence_ids=";".join("EV-R9E1BC-" + key for key in source_ids),
        conditions="Conditional internal guidance; verify the customer's requested construction and reported inputs.",
        limitations="No universal line, length, time, growth prediction, medical inference, or personalized suitability claim.",
        uncertainty="Technique and individual preference vary; missing coverage and routine information remain unknown.",
        disposition="attach"))
    inventory.append(dict(doc_id=doc_id, canonical_targets=targets, claim_id="draft-" + claim_id,
        source_ids=source_ids, statement=statement))

for n, (key, title, publisher, url, section) in enumerate(sources, 1):
    append("15_Evidence", dict(collection_record_id=f"R9E1BC-E{n:02d}", domain="KE7",
        evidence_id="EV-R9E1BC-" + key, source_title=title, author_org=publisher,
        source_type="PROFESSIONAL", locator=url, accessed_section=section,
        notes_unresolved="Page accessed 2026-12-26; bounded paraphrase, not a universal style or suitability claim."))

for filename, rows in (("claims.csv", claims), ("scope.csv", scopes)):
    with (OUT / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
(OUT / "allocations.json").write_text("[]\n", encoding="utf-8")
(OUT / "evidence_inventory.json").write_text(json.dumps({
    "sources": [dict(zip(("id", "title", "publisher", "url", "section"), source)) for source in sources],
    "updates": inventory,
}, indent=2) + "\n", encoding="utf-8")

path = OUT / "R9E1BC_BEARD_GROOMING_UPDATES.xlsx"
wb.save(path)
with ZipFile(path) as archive:
    parts = {name: archive.read(name) for name in archive.namelist()}
parts["xl/_rels/workbook.xml.rels"] = parts["xl/_rels/workbook.xml.rels"].replace(
    b'Target="/xl/worksheets/', b'Target="worksheets/'
)
with ZipFile(path, "w", ZIP_DEFLATED) as archive:
    for name, data in parts.items():
        archive.writestr(name, data)
print(json.dumps({"updates": len(updates), "records": 2, "sources": len(sources), "workbook": str(path)}))
