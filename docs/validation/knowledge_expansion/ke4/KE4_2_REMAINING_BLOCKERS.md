# KE4.2 — Remaining Blockers

| Blocker | Limitation | Importer behavior | Pilot impact | Resolution condition |
|---|---|---|---|---|
| RG-01 face entity | No FFO face record type | Rows hold with reason | 3 face entries blocked | AD-1 approval (linked completion design) |
| RG-04 scenario identity | No scenario record type | Occasion completions only | KE12 scenario entries collectible as terms | AD-4 decision |
| RG-06 remainder (12 fields) | waist_rise, garment volume, collar/heel splits, hair zones/fringe/growth, care, effort/products/barber, aesthetic characteristic_* | Populated → hold with field list | Affects any pilot entry populating them | Itemized narrow schema proposals + approval |
| RG-09 evidence registry persistence | No authoritative registry store; claim attachment only via explicit doc#claim refs | Sidecar registry; unknown refs hold | Pilot evidence collectible; attachment needs explicit claim refs in related_records | AD-6 sidecar-vs-store decision |
| RG-10/AD-7 review metadata | No FFO review fields; eligibility forbidden from workbook | Stripped + warned | Review-required pilot examples collectible as workflow only | Governance register (humans) |
| RG-11 modernism/hip-hop | Objects have no canonical terms | Warn-only (baseline-exempt in snapshot check) | None (no pilot entries) | AD-8 identity decision |
| VisualManifest conversion | Models require fields KE2 rows lack (license evidence, accessed, attribution…) | Attempt+hols; sidecar retained | Pilot visuals metadata-only until conversion designed | KE4.2+ manifest mapping design (AD) |
| Garment subcategory | KE2 sheet lacks subcategory (schema-required for creates) | Garment creates fail validation → hold | KE9A pilot entries are updates (unaffected) | Workbook field addition (KE2 amendment) or create-block accepted |
| Real canonical identities | Minting is governance, not importer | Non-synthetic creates hold | 2 TO-CREATE pilot entries blocked | Identity approval step |
| KE7/KE9C/KE11 untested transforms | Code paths exist, no executed test yet | Implemented-but-untested status | Pilot in those domains needs first synthetic dry-run batch | KE4.2 follow-up batch or pilot-batch-1 dry-run |

None of these block pilot *collection* on supported paths; RG-01/RG-11/identity
items block *ingestion* of their specific entries.
