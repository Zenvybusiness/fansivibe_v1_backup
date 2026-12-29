"""Master Collection Workbook generator & safe bulk importer (VC-03D).

Zero extra dependencies (stdlib zipfile + xml.etree.ElementTree).
Reuses the safe-ZIP/formula-rejection principles of `app/data/ffo/excel_import.py`.
Always imports rows as `pending_review` / `not_published` (never auto-publishes).
Never mutates M3 knowledge corpus.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import io
import json
import re
from typing import Any, Optional
from datetime import datetime, timezone
from uuid import UUID, uuid4
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
import zipfile

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.catalogue_service import (
    CatalogueError,
    add_knowledge_mapping,
    add_offer,
    add_variant,
    create_draft_entry,
    set_look_components,
    update_entry,
)
from app.domain.catalogue_contract import (
    CONTENT_FAMILIES,
    load_category_inventory,
    load_knowledge_eligibility_index,
    valid_category_pairs,
)
from app.infrastructure.db.models import CatalogueEntry, CatalogueImportBatch

MAX_XLSX_BYTES = 25 * 1024 * 1024
MAX_ROWS = 50_000
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_REL_NS = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}
_COL_RE = re.compile(r"^([A-Z]+)")

WORKBOOK_SHEETS: list[tuple[str, list[str]]] = [
    ("01_Instructions", ["section", "instruction"]),
    (
        "02_Category_Vocabulary",
        ["domain_id", "domain", "content_family", "primary_category", "primary_subcategory", "collection_code_prefix", "proposed_target", "first_100_target", "m3_entity_kind"],
    ),
    ("03_Clothing", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "prod_brand", "prod_fit", "prod_materials", "prod_colors", "prod_pattern", "prod_formality", "prod_seasonality", "source_layer"]),
    ("04_Footwear", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "prod_brand", "prod_materials", "prod_colors", "prod_formality", "prod_seasonality", "source_layer"]),
    ("05_Hairstyles", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "app_length_band", "app_texture_compat", "app_density_req", "app_fade_height", "app_styling_finish", "app_maintenance_level", "app_barber_instructions", "source_layer"]),
    ("06_Beard_Moustache", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "app_length_band", "app_density_req", "app_maintenance_level", "app_barber_instructions", "source_layer"]),
    ("07_Grooming_Products", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "prod_brand", "prod_ingredients_verified", "prod_care_notes", "source_layer"]),
    ("08_Grooming_Routines", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "edu_guide_format", "edu_difficulty", "edu_time_required_min", "edu_frequency", "edu_steps", "edu_do_list", "edu_dont_list", "source_layer"]),
    ("09_Accessories", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "prod_brand", "prod_materials", "prod_colors", "prod_formality", "source_layer"]),
    ("10_Complete_Outfits", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "look_occasion_context", "look_climate_suitability", "look_layering_count", "source_layer"]),
    ("11_Hair_Beard_Combos", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "look_occasion_context", "app_maintenance_level", "app_barber_instructions", "source_layer"]),
    ("12_Color_Palettes", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "app_palette_hex_swatches", "app_contrast_level", "app_undertone_notes", "source_layer"]),
    ("13_Aesthetics", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "app_contrast_level", "source_layer"]),
    ("14_Face_Education", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "edu_guide_format", "edu_steps", "edu_do_list", "edu_dont_list", "source_layer"]),
    ("15_Body_Fit_Education", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "edu_guide_format", "edu_steps", "edu_do_list", "edu_dont_list", "source_layer"]),
    ("16_Styling_Guides", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "edu_guide_format", "edu_difficulty", "edu_time_required_min", "edu_steps", "edu_do_list", "edu_dont_list", "source_layer"]),
    ("17_Occasion_Lifestyle", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "edu_guide_format", "edu_steps", "edu_do_list", "edu_dont_list", "source_layer"]),
    ("18_Trends", ["collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "trd_scope", "trd_season_window", "trd_stage", "trd_source_citations", "trd_evidence_confidence", "source_layer"]),
    ("19_Media_Assets_Rights", ["collection_code", "media_asset_role", "sort_order", "media_provider", "media_source_page_url", "media_license_label", "media_license_source_url", "media_attribution_text", "media_rights_status", "local_filename_or_ref"]),
    ("20_Product_Variants", ["collection_code", "var_sku", "var_gtin", "var_size", "var_color"]),
    ("21_Retailer_Offers", ["collection_code", "off_retailer_slug", "off_product_url", "off_affiliate_url", "off_price", "off_original_price", "off_currency", "off_in_stock", "off_last_checked_at"]),
    ("22_Knowledge_Mappings", ["collection_code", "canonical_doc_id", "mapping_role", "mapping_notes"]),
    ("23_Look_Components", ["look_collection_code", "slot_name", "component_collection_code", "is_required", "sort_order", "placeholder_label"]),
    ("24_Review_Validation", ["collection_code", "reviewer_name", "review_decision", "rights_verified", "factuality_checked", "rejection_reason", "reviewed_at"]),
    ("25_Collection_Progress", ["domain", "primary_subcategory", "content_family", "proposed_target", "first_100_target", "collected_count"]),
]

CONTENT_SHEET_NAMES = {
    s[0] for s in WORKBOOK_SHEETS[2:18]
}


def _col_letter(idx: int) -> str:
    result = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        result = chr(65 + rem) + result
    return result


def _col_index(ref: str) -> int:
    m = _COL_RE.match(ref or "A")
    if not m:
        return 0
    val = 0
    for ch in m.group(1):
        val = val * 26 + (ord(ch) - 64)
    return val - 1


def _build_sheet_xml(rows: list[list[Any]]) -> bytes:
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        "<sheetData>",
    ]
    for r_idx, row in enumerate(rows, start=1):
        lines.append(f'<row r="{r_idx}">')
        for c_idx, val in enumerate(row):
            if val is None or val == "":
                continue
            ref = f"{_col_letter(c_idx)}{r_idx}"
            text = escape(str(val))
            lines.append(f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>')
        lines.append("</row>")
    lines.append("</sheetData></worksheet>")
    return "".join(lines).encode("utf-8")


def generate_xlsx_bytes(sheet_data: Optional[dict[str, list[list[Any]]]] = None) -> bytes:
    """Build a valid multi-sheet .xlsx file using pure Python stdlib."""
    buf = io.BytesIO()
    inv = load_category_inventory()
    data_map = sheet_data or {}
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        ct_overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(WORKBOOK_SHEETS) + 1)
        )
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            f"{ct_overrides}</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        wb_sheets = "".join(
            f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
            for i, (name, _) in enumerate(WORKBOOK_SHEETS, start=1)
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f"<sheets>{wb_sheets}</sheets></workbook>",
        )
        wb_rels = "".join(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(WORKBOOK_SHEETS) + 1)
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{wb_rels}</Relationships>',
        )
        for i, (name, headers) in enumerate(WORKBOOK_SHEETS, start=1):
            rows: list[list[Any]] = [headers]
            if name == "01_Instructions" and name not in data_map:
                rows.extend([
                    ["No Formulas", "Do not use Excel formulas; importer rejects formula cells."],
                    ["Safe Landing", "All imported rows enter as pending_review / not_published drafts."],
                    ["No Fabrication", "Leave unknown price, material, ingredient, or compatibility blank."],
                    ["D1 Knowledge", "Reference existing M3 doc_ids only; do not recollect or mutate M3."],
                    ["D5 Ethnic Footwear", "Kolhapuri -> Sandals and slides; jutti/mojari -> Traditional footwear; share tag ethnic_footwear."],
                ])
            elif name == "02_Category_Vocabulary" and name not in data_map:
                for r in inv:
                    rows.append([
                        r["domain_id"], r["domain"], r["content_family"], r["primary_category"],
                        r["primary_subcategory"], r["collection_code_prefix"], r["proposed_target"],
                        r["first_100_target"], r["m3_entity_kind"],
                    ])
            elif name == "25_Collection_Progress" and name not in data_map:
                for r in inv:
                    rows.append([r["domain"], r["primary_subcategory"], r["content_family"], r["proposed_target"], r["first_100_target"], 0])
            elif name in data_map:
                rows.extend(data_map[name])
            zf.writestr(f"xl/worksheets/sheet{i}.xml", _build_sheet_xml(rows))
    return buf.getvalue()


def parse_xlsx_safely(raw_bytes: bytes) -> dict[str, list[dict[str, str]]]:
    """Safely parse .xlsx rejecting formula cells and oversized payloads."""
    if not raw_bytes or len(raw_bytes) > MAX_XLSX_BYTES:
        raise CatalogueError("Workbook empty or exceeds 25 MB limit.", status_code=422, code="INVALID_WORKBOOK")
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw_bytes))
    except zipfile.BadZipFile as exc:
        raise CatalogueError(f"Invalid XLSX file: {exc}", status_code=422, code="INVALID_WORKBOOK")

    with zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", _NS):
                shared_strings.append("".join(t.text or "" for t in si.findall(".//m:t", _NS)))

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {
            rel.attrib["Id"]: rel.attrib["Target"].lstrip("/")
            for rel in rels_root.findall("r:Relationship", _REL_NS)
        }
        sheets: dict[str, list[dict[str, str]]] = {}
        for sh in wb_root.findall(".//m:sheet", _NS):
            name = sh.attrib.get("name", "")
            rid = sh.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id", "")
            target = rel_map.get(rid, "")
            if not target.startswith("xl/"):
                target = f"xl/{target}"
            if target not in zf.namelist():
                continue
            ws_root = ET.fromstring(zf.read(target))
            raw_rows = ws_root.findall(".//m:sheetData/m:row", _NS)
            if len(raw_rows) > MAX_ROWS:
                raise CatalogueError(f"Sheet '{name}' exceeds {MAX_ROWS} row limit.", status_code=422, code="INVALID_WORKBOOK")
            if not raw_rows:
                sheets[name] = []
                continue

            def read_row(el: ET.Element) -> dict[int, str]:
                out: dict[int, str] = {}
                for c in el.findall("m:c", _NS):
                    if c.find("m:f", _NS) is not None:
                        raise CatalogueError(
                            f"Formula cell rejected in sheet '{name}' ({c.attrib.get('r')}).",
                            status_code=422,
                            code="FORMULA_REJECTED",
                        )
                    idx = _col_index(c.attrib.get("r", "A"))
                    ctype = c.attrib.get("t", "")
                    if ctype == "inlineStr":
                        val = "".join(t.text or "" for t in c.findall(".//m:t", _NS))
                    elif ctype == "s":
                        v = c.find("m:v", _NS)
                        val = shared_strings[int(v.text)] if v is not None and v.text is not None else ""
                    else:
                        v = c.find("m:v", _NS)
                        val = v.text if v is not None and v.text is not None else ""
                    out[idx] = val.strip()
                return out

            header_map = read_row(raw_rows[0])
            records: list[dict[str, str]] = []
            for r_el in raw_rows[1:]:
                rmap = read_row(r_el)
                if not any(rmap.values()):
                    continue
                rec = {hdr: rmap.get(idx, "") for idx, hdr in header_map.items() if hdr}
                records.append(rec)
            sheets[name] = records
        return sheets


def _split_list(raw: str) -> list[str]:
    return [x.strip() for x in re.split(r"[,;|]", raw or "") if x.strip()]


def run_workbook_import(
    db: Session,
    *,
    raw_bytes: bytes,
    source_filename: str,
    actor_id: str,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Validate and optionally import a VC-02I workbook idempotently."""
    file_sha = hashlib.sha256(raw_bytes).hexdigest()
    sheets = parse_xlsx_safely(raw_bytes)
    pairs = valid_category_pairs()
    k_index = load_knowledge_eligibility_index()

    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    actions: list[dict[str, Any]] = []
    seen_codes: dict[str, str] = {}

    entry_rows: list[tuple[str, int, dict[str, str]]] = []
    for sh_name in sorted(CONTENT_SHEET_NAMES):
        for r_idx, row in enumerate(sheets.get(sh_name, []), start=2):
            code = (row.get("collection_code") or "").strip().upper()
            if not code:
                errors.append({"sheet": sh_name, "row": r_idx, "field": "collection_code", "message": "Missing collection_code."})
                continue
            if code in seen_codes:
                errors.append({"sheet": sh_name, "row": r_idx, "field": "collection_code", "message": f"Duplicate code in workbook (first seen in {seen_codes[code]})."})
                continue
            seen_codes[code] = sh_name
            fam = (row.get("content_family") or "").strip().upper()
            cat = (row.get("primary_category") or "").strip()
            subcat = (row.get("primary_subcategory") or "").strip()
            if fam not in CONTENT_FAMILIES:
                errors.append({"sheet": sh_name, "row": r_idx, "field": "content_family", "message": f"Invalid family: {fam}"})
                continue
            if (cat, subcat) not in pairs:
                errors.append({"sheet": sh_name, "row": r_idx, "field": "primary_subcategory", "message": f"Invalid category pair: {cat} / {subcat}"})
                continue
            if not (row.get("title") or "").strip() or len((row.get("short_description") or "").strip()) < 10:
                errors.append({"sheet": sh_name, "row": r_idx, "field": "title/short_description", "message": "Title required and short_description >= 10 chars."})
                continue
            entry_rows.append((sh_name, r_idx, row))

    # Validate knowledge references
    for r_idx, row in enumerate(sheets.get("22_Knowledge_Mappings", []), start=2):
        doc_id = (row.get("canonical_doc_id") or "").strip()
        if k_index and doc_id and doc_id not in k_index:
            errors.append({"sheet": "22_Knowledge_Mappings", "row": r_idx, "field": "canonical_doc_id", "message": f"Unknown M3 doc_id: {doc_id}"})

    # Classify create / update / noop
    counts = {"create": 0, "update": 0, "noop": 0}
    for sh_name, r_idx, row in entry_rows:
        code = row["collection_code"].strip().upper()
        existing = db.execute(select(CatalogueEntry).where(CatalogueEntry.collection_code == code)).scalar_one_or_none()
        if existing is None:
            counts["create"] += 1
            actions.append({"sheet": sh_name, "row": r_idx, "collection_code": code, "action": "create"})
        elif existing.title == row["title"].strip() and existing.short_description == row["short_description"].strip():
            counts["noop"] += 1
            actions.append({"sheet": sh_name, "row": r_idx, "collection_code": code, "action": "noop"})
        else:
            counts["update"] += 1
            actions.append({"sheet": sh_name, "row": r_idx, "collection_code": code, "action": "update"})

    batch = CatalogueImportBatch(
        id=uuid4(),
        created_at=datetime.now(timezone.utc),
        source_filename=source_filename,
        file_sha256=file_sha,
        dry_run=dry_run,
        status="validated" if (dry_run and not errors) else ("failed" if errors else "imported"),
        actor_id=actor_id,
        report_json={"counts": counts, "error_count": len(errors), "warning_count": len(warnings)},
    )
    db.add(batch)
    db.flush()

    if not dry_run and not errors:
        ext_keys_skip = {"collection_code", "content_family", "primary_category", "primary_subcategory", "title", "subtitle", "short_description", "secondary_tags", "source_layer"}
        for sh_name, _r_idx, row in entry_rows:
            code = row["collection_code"].strip().upper()
            ext: dict[str, Any] = {}
            for k, v in row.items():
                if k in ext_keys_skip or v == "":
                    continue
                if k in ("prod_materials", "prod_colors", "prod_seasonality", "app_texture_compat", "app_palette_hex_swatches", "look_climate_suitability", "trd_source_citations", "edu_do_list", "edu_dont_list", "app_barber_instructions"):
                    ext[k] = _split_list(v)
                else:
                    ext[k] = v
            payload = {
                "collection_code": code,
                "content_family": row["content_family"].strip().upper(),
                "primary_category": row["primary_category"].strip(),
                "primary_subcategory": row["primary_subcategory"].strip(),
                "title": row["title"].strip(),
                "subtitle": row.get("subtitle") or None,
                "short_description": row["short_description"].strip(),
                "secondary_tags": _split_list(row.get("secondary_tags", "")),
                "source_layer": row.get("source_layer") or "editorial_judgment",
                "extension_payload": ext,
            }
            existing = db.execute(select(CatalogueEntry).where(CatalogueEntry.collection_code == code)).scalar_one_or_none()
            if existing is None:
                create_draft_entry(db, payload=payload, actor_id=actor_id, import_batch_id=batch.id)
            elif not (existing.title == payload["title"] and existing.short_description == payload["short_description"]):
                update_entry(db, entry_id=existing.id, payload=payload, actor_id=actor_id)

        # Variants
        for row in sheets.get("20_Product_Variants", []):
            code = (row.get("collection_code") or "").strip().upper()
            entry = db.execute(select(CatalogueEntry).where(CatalogueEntry.collection_code == code)).scalar_one_or_none()
            if entry and entry.content_family == "A":
                add_variant(db, entry_id=entry.id, payload={"sku": row.get("var_sku") or None, "gtin": row.get("var_gtin") or None, "size": row.get("var_size") or None, "color": row.get("var_color") or None}, actor_id=actor_id)

        # Offers
        for row in sheets.get("21_Retailer_Offers", []):
            code = (row.get("collection_code") or "").strip().upper()
            entry = db.execute(select(CatalogueEntry).where(CatalogueEntry.collection_code == code)).scalar_one_or_none()
            if entry and entry.content_family == "A" and row.get("off_retailer_slug"):
                add_offer(db, entry_id=entry.id, payload={"retailer_slug": row["off_retailer_slug"], "product_url": row.get("off_product_url", ""), "affiliate_url": row.get("off_affiliate_url") or None, "price": row.get("off_price") or None, "original_price": row.get("off_original_price") or None, "currency": row.get("off_currency") or "INR", "in_stock": row.get("off_in_stock", "true").lower() == "true", "last_checked_at": row.get("off_last_checked_at") or None}, actor_id=actor_id)

        # Knowledge mappings
        for row in sheets.get("22_Knowledge_Mappings", []):
            code = (row.get("collection_code") or "").strip().upper()
            entry = db.execute(select(CatalogueEntry).where(CatalogueEntry.collection_code == code)).scalar_one_or_none()
            if entry and row.get("canonical_doc_id"):
                add_knowledge_mapping(db, entry_id=entry.id, canonical_doc_id=row["canonical_doc_id"].strip(), mapping_role=row.get("mapping_role") or "primary", notes=row.get("mapping_notes") or None, actor_id=actor_id)

        # Look components
        by_look: dict[str, list[dict[str, Any]]] = {}
        for row in sheets.get("23_Look_Components", []):
            lk = (row.get("look_collection_code") or "").strip().upper()
            if lk:
                by_look.setdefault(lk, []).append({
                    "slot_name": row.get("slot_name") or "item",
                    "component_collection_code": (row.get("component_collection_code") or "").strip().upper() or None,
                    "is_required": (row.get("is_required") or "true").lower() == "true",
                    "sort_order": int(row.get("sort_order") or 0),
                    "placeholder_label": row.get("placeholder_label") or None,
                })
        for lk, comps in by_look.items():
            entry = db.execute(select(CatalogueEntry).where(CatalogueEntry.collection_code == lk)).scalar_one_or_none()
            if entry and entry.content_family == "C":
                set_look_components(db, entry_id=entry.id, components=comps, actor_id=actor_id)

    db.commit()
    return {
        "batch_id": str(batch.id),
        "source_filename": source_filename,
        "file_sha256": file_sha,
        "dry_run": dry_run,
        "status": batch.status,
        "counts": counts,
        "errors": errors,
        "warnings": warnings,
        "actions": actions,
    }
