# Module 3 development capability report

Date: 2026-12-19. Development boundary: `DEC-045`. Amendments A1, A2, A3a and
A3b are approved by `DEC-047` for development fixture implementation only.

## Baseline preserved

| Measure | Value |
| --- | --- |
| Authoritative corpus | 489 documents (unchanged) |
| Base digest | `e6319031…1e30` (unchanged) |
| Published digest | `88bbc3ea…8083` (unchanged) |
| Full digest | `6836d8e7…9b98` (unchanged) |
| Customer-visible terms | 54 (unchanged) |
| Development overlay | 10 batches, 156 draft records (90 creates, 66 updates), 579 merged |

## Implemented capability

- `staging_governance.CREATE_SHAPES` has 29 shapes: the original 6 operational
  shapes plus 23 approved development shapes (7 term creates, 9 rule creates,
  7 relationship creates). The original 6 are frozen through
  `_OPERATIONAL_SOURCE_SHAPES` and `OPERATIONAL_CREATE_SHAPES`; operational
  authority is unchanged.
- A1 term creates are available for KE7 grooming, KE9A garment, KE9B footwear,
  KE9C accessory, KE10 outfit, KE11 aesthetic and KE12 occasion. KE13 trend
  terms remain collection-only.
- A2 rule creates are available for KE7 grooming; KE9A garment and
  garment_construction; KE9B footwear; KE9C accessory; KE10 outfit; KE11
  aesthetic; KE12 occasion; and KE13 trend.
- A3a relationship creates are available for KE7 grooming, KE9A garment, KE9B
  footwear, KE9C accessory, KE10 outfit, KE11 aesthetic and KE12 occasion.
- A3b relationship updates resolve the target domain from the relationship
  endpoints instead of requiring `entity_kind` on the relationship document.
  Tagged color relationships authorize KE8 color; untagged belt/trousers
  relationships authorize KE9A or KE9C; unresolved or unmapped endpoints are
  rejected.
- Fixture planning uses reserved allocations and `proposed_label` matching.
  Term creates require `display_name == allocation.name`, empty aliases, no
  variant and no existing identity; staged IDs use the reserved `scope.doc_id`.
  KE10 outfit/color formula separation uses the effective record class from
  explicit `record_class` or the allocation scope.
- Minimal create defaults keep A1 payloads schema-valid: accessory `category`
  maps to `payload.subcategory`; grooming creates default `style` to the
  allocation name; garment/accessory creates default `subcategory` to the
  allocation name when absent.
- Still not authorized: alias/variant creates or routing, grouped palette and
  formula identities, trend term creates, KE13 relationship creates, KE8 rule
  or non-hair principle creates, operational or production activation,
  publication, customer eligibility and Module 4 changes.

## Validation

| Check | Result |
| --- | --- |
| `py_compile` on `staging_governance.py` and `excel_import.py` | passed |
| `backend/tests/test_module3_dev_capability.py` | 39 passed |
| `backend/tests/test_ffo_excel_import.py` | 81 passed, 1 expected duplicate-ZIP warning |
| `backend/tests/test_gg3_o2_operational_ingest.py` | 31 passed |
| `backend/tests/test_gg33_protected_staging.py` | 39 passed |
| Combined `test_gg3_o2_operational_ingest.py` + `test_gg33_protected_staging.py` command | exceeded 420 s tool timeout; both suites pass individually |
| Isolated fixture integration | 24 approved creates (8 terms including two outfits, 9 rules, 7 relationships), 24 claims and evidence staged and validated |
| Shape and freeze assertions | 29 total, operational source set frozen at 6 |
| Term-create schema checks | all 7 A1 domains valid |
| A3b relationship update checks | tagged, untagged and unmapped accept/reject cases pass |
| `dev_knowledge.py verify` | 10 batches, 156 draft records, 579 merged, all draft |
| Authoritative base, compatibility and customer boundary | unchanged and passing |

The integration fixtures are synthetic test documents and are never counted as
fashion knowledge or written to the authoritative corpus.
