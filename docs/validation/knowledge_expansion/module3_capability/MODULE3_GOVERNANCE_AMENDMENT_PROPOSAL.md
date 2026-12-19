# Module 3 capability mapping and governance amendment proposal

Status: accepted as `DEC-047` on 2026-12-19 for development fixture
implementation only under `DEC-045`. Development overlay: 489 authoritative
documents, 156 overlay records (90 creates, 66 updates), 10 batches, merged
development index 579. Production remains 489 documents and 54 customer-visible
terms.

## What the existing contract supported before this amendment

| Representation | Development status |
| --- | --- |
| Term updates for KE7-KE12 | Supported through the GG3.2 fixture authority on the domain's own sheet |
| Garment construction-term updates | Supported after resolving the `garment_construction` entity-kind mismatch (KE9A still uses `05_Garments`) |
| Rule updates for existing domain rules | Supported when the target rule's entity kind belongs to the domain |
| Evidence and draft claims | Supported on any staged update through `15_Evidence` plus the exact claims CSV |
| Term creates | Only KE6 hair and KE8 color (`CREATE_SHAPES`) |
| Relationship creates | Only KE6 hair and KE8 color |
| Aliases and variant edits | Denied |

The full per-domain matrix is `MODULE3_CAPABILITY_MATRIX.csv`.

## Verified gaps that need a decision

1. **Term creates for the remaining domains.** KE7, KE9A, KE9B, KE9C, KE10,
   KE11 and KE12 have no `CREATE_SHAPES` entry. KE13 trends are excluded and
   remain collection-only.
2. **Relationship creates for the remaining domains.** No shape exists for
   KE7-KE13.
3. **Relationship updates.** Relationship documents carry no `entity_kind`, so
   the domain-kind check rejects their update even where a rule grant exists.
4. **Rule/principle creates for the remaining domains.** Only the KE6 hair
   shapes exist.
5. **Aliases and variants** remain reserved-label or allocation-only work.
6. **Grouped identities** (color palettes, outfit formulas) remain deferred.

## Approved amendment A1 - development term-create shapes

Add to `staging_governance.CREATE_SHAPES`:

```
("KE7",  "03_Beard_Grooming",         "term", "grooming")
("KE9A", "05_Garments",               "term", "garment")
("KE9B", "06_Footwear",               "term", "footwear")
("KE9C", "07_Accessories",            "term", "accessory")
("KE10", "08_Outfits",                "term", "outfit")
("KE11", "09_Aesthetics",             "term", "aesthetic")
("KE12", "10_Occasions_Lifestyle",    "term", "occasion")
```

`record_class` stays the workbook `record_type` (`term`) except where a domain
contract already defines another class. Each allocation still requires a real
reserved `term-*` ID, a canonical ID, and the name/family/profile evidence the
existing checks require.

## Approved amendment A2 - development rule-create shapes

```
("KE7",  "13_Rules", "rule", "grooming")
("KE9A", "13_Rules", "rule", "garment")
("KE9A", "13_Rules", "rule", "garment_construction")
("KE9B", "13_Rules", "rule", "footwear")
("KE9C", "13_Rules", "rule", "accessory")
("KE10", "13_Rules", "rule", "outfit")
("KE11", "13_Rules", "rule", "aesthetic")
("KE12", "13_Rules", "rule", "occasion")
("KE13", "13_Rules", "rule", "trend")
```

Rule IDs must start with `rule-` and carry no canonical ID, matching the
existing planner contract.

## Approved amendment A3 - relationship records

A3a, creates: add one relationship shape per domain (`14_Relationships`) with
the domain's primary entity kind. A3b, updates: resolve the target's domain
from its endpoints instead of requiring `entity_kind` on the relationship
document. A3b changes an authorization check and needs explicit approval.

## Not proposed now

- Alias creates or routing: the governance register reserves labels only.
- Grouped palette/formula identities: still needs grouped identity and parent
  binding.
- Trend knowledge creates: separate trend governance.
- Broader operational or production authorization: the operational authority
  remains limited to its current exact shapes.

## Approval recorded

`DEC-047` (2026-12-19) approved A1, A2, A3a and A3b for development fixture
implementation only under `DEC-045`. The code, isolated validation results and
remaining boundaries are recorded in `MODULE3_CAPABILITY_REPORT.md` and
`MODULE3_CAPABILITY_MATRIX.csv`. The operational authority remains frozen to
its original six shapes, and alias, grouped-identity, trend-term and
production gates are unchanged.
