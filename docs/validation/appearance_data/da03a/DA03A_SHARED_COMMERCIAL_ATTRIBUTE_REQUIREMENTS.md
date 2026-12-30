# DA-03A Shared Commercial Attribute Requirements

**Purpose:** handoff of exact data required from the commercial catalogue owner to support practical decisions. This is a field-level contract over existing product, variant, offer and evaluator representations; it does not create a schema or change commercial implementation.

## Ownership and mapping

| Commercial fact | Existing consumer representation | Required capture and scope |
|---|---|---|
| Product identity, category, brand, source | `CatalogProductRecord` identity/category/subcategory/brand/source and timestamps; `Product.attributes` | Stable source product identifier, normalized category, manufacturer/brand as stated, source reference and observed/updated time. Do not infer brand or category from an image. |
| Variant and size | Existing `ProductVariant` id/SKU/GTIN/size/color/attributes; evaluator `size_label`, `brand` | Tie every size and dimension to the exact variant and size system. Preserve original label and brand. No cross-brand equivalence or conversion unless an existing authorized source explicitly supports it. |
| Garment dimensions | Existing `GarmentMeasurement` record and `FashionCandidateInput.garment_measurements_cm` | For each known measurement: named `point`, numeric value, unit, definition/basis (for example length, circumference, or flat width), variant id, source, confirmation/verification status, uncertainty if available, and measurement time. Do not omit basis. If the consumer only accepts centimeter maps, map only sourced centimeter values with unambiguous points; retain the richer source record upstream. |
| Ease | `FashionCandidateInput.ease_allowance_cm` | Only measured or manufacturer-specified ease for the exact garment variant and matching named body/garment points. Identify basis and source in product attributes/provenance. Never calculate or populate generic ease thresholds. |
| Footwear dimensions and construction | `FashionCandidateInput.footwear_dimensions`, `brand`, `size_label`, construction attributes; `footwear_evaluation` | Preserve exact size-system label and brand. Include verified internal length, width/fit width and other dimensions only if supplier provides them with unit, basis, variant and source. Also capture construction facts relevant to explicit restrictions (heel, closure, sole, materials). Missing dimension is null/absent, not estimated. This data does not bypass POL-14. |
| Accessories | `FashionCandidateInput.accessory_dimensions`, `bag_capacity_liters`, `adjustable`, `functional_characteristics`, construction attributes | Named dimension points with units/basis, exact variant, source and verification; capacity with unit; adjustment range/mechanism when specified; material/construction and intended functional properties as explicit source claims. Do not label dimensions as personal fit evidence without a supported customer counterpart and applicable policy. |
| Price and availability | Existing `RetailerOffer` / candidate price, currency and availability | Offer/variant association, currency, availability/in-stock state, source and last-checked timestamp. Unknown or stale is unavailable/unknown for a current claim, never fabricated. |
| Material, care, activity and formality descriptors | Existing candidate attribute mapping (`material`, `composition_percentages`, `activity`, `formality`, `occasion`, `practical_features`) | Only source-backed product claims, with source reference and variant applicability where it can vary. Keep unknown if absent. |

## Handoff record shape (illustrative, existing names only)

```json
{
  "product_id": "source product identifier",
  "brand": "manufacturer brand as sourced",
  "source": "source reference",
  "source_updated_at": "source timestamp",
  "variant": {
    "variant_id": "exact variant identifier",
    "size_label": "original label",
    "size_system": "source system",
    "attributes": {
      "garment_measurements_cm": {},
      "ease_allowance_cm": {},
      "footwear_dimensions": {},
      "accessory_dimensions": {}
    }
  }
}
```

Only applicable, sourced fields should be populated. Empty objects mean no verified data. `GarmentMeasurement` is the richer existing measurement record when provenance, units, basis and verification must travel together. The example does not imply any values or require all domains on each product.

## Integration boundary

The commercial owner owns collection, normalization at the existing catalogue boundary, variant linkage, retailer offers and source/provenance. The decision evaluator consumes supported attributes and returns unknown or policy-blocked when required facts are absent. No catalogue write, migration, product collection, mapping expansion or commercial code change is included in DA-03A. The documented gap is that current candidate conversion accepts simple centimeter maps and domain-specific dimension mappings, while the source-rich garment measurement record is not demonstrated as wired from commercial records; coordination is required before extending that mapping.
