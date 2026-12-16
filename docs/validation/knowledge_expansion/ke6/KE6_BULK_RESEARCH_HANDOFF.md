# KE6 bulk research handoff

Standardized dataset template: `KE6_BULK_INGESTION_DATASET_TEMPLATE.csv` (66 rows, pre-filled from existing registers, external-knowledge fields empty). This is not stored knowledge.

For every row, collect and return the following in the template columns:

- `proposed_canonical_id`, `proposed_doc_id` (reuse an existing identity when the row is a variant  -  do not mint a redundant standalone term).
- `parent_identity`, `parent_version_digest` for any variant binding.
- One or more `source_url`, `source_title`, `author_org`, `source_type`, `accessed_section` with locator-backed professional or educational evidence.
- `claim_type`, `statement`, `support` (`supported`/`limited`/`unknown`), `conditions`, `limitations`, `uncertainty`.
- `profile_json` matching the hair schema (family, construction_class, construction, variation_axes, claim_references).
- `notes` for anything unresolved; leave fields empty rather than guess.

Rows with an existing `research_batch` reference must reuse that research before any new collection.

## KE6-B01 (medium_and_long_layered, P1)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-070 | Long layers | Evidence improvement (reuse existing research) |  | KE6-R04  |

## KE6-B02 (medium_and_long_layered, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-067 | Modern shag | Variant representation |  |   |
| KE6-068 | Wolf cut | Variant representation |  |   |
| KE6-069 | Butterfly cut | Variant representation |  |   |
| KE6-072 | Feathered layers | Existing profile enrichment |  |   |
| KE6-073 | U-shaped layered cut | Variant representation |  |   |
| KE6-074 | V-shaped layered cut | Variant representation |  |   |

## KE6-B03 (braids, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-078 | Knotless braids | Existing profile enrichment |  |   |
| KE6-079 | Feed-in braids | Existing profile enrichment |  |   |
| KE6-083 | Crown braid | Variant representation |  |   |
| KE6-084 | Waterfall braid | Existing profile enrichment |  |   |
| KE6-085 | Fulani braids | Variant representation |  |   |

## KE6-B04 (natural_texture, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-042 | Tapered Afro | Variant representation |  |   |
| KE6-043 | High-top Afro | Variant representation |  |   |
| KE6-046 | Curly shag | Variant representation |  |   |
| KE6-047 | Curly fringe | Existing profile enrichment |  |   |
| KE6-048 | Natural wavy layers | Variant representation |  |   |

## KE6-B05 (pixie, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-052 | Long pixie | Variant representation |  |   |
| KE6-053 | Textured pixie | Variant representation |  |   |
| KE6-054 | Asymmetrical pixie | Variant representation |  |   |
| KE6-055 | Undercut pixie | Variant representation |  |   |
| KE6-057 | Short feathered layers | Existing profile enrichment |  |   |

## KE6-B06 (bob_and_lob, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-061 | Asymmetrical bob | Variant representation |  |   |
| KE6-062 | French bob | Variant representation |  |   |
| KE6-063 | Layered bob | Variant representation |  |   |
| KE6-064 | Curly bob | Variant representation |  |   |

## KE6-B07 (parted, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-029 | Hard-part hairstyle | Existing profile enrichment |  |   |
| KE6-031 | Off-center curtains | Variant representation |  |   |
| KE6-032 | Side-swept fringe | Existing profile enrichment |  |   |
| KE6-033 | Deep side-part hairstyle | Variant representation |  |   |

## KE6-B08 (swept, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-035 | Disconnected slick-back | Variant representation |  |   |
| KE6-036 | Natural swept-back | Variant representation |  |   |
| KE6-037 | Brushed-back layered hairstyle | Variant representation |  |   |
| KE6-040 | Long swept-back hairstyle | Variant representation |  |   |

## KE6-B09 (lifted, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-017 | Classic quiff | Variant representation |  |   |
| KE6-018 | Modern pompadour | Variant representation |  |   |
| KE6-021 | Brushed-up undercut | Variant representation |  |   |

## KE6-B10 (tied_and_arranged, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-095 | Top knot | Variant representation |  |   |
| KE6-096 | Chignon | Variant representation |  |   |
| KE6-100 | Double buns | Variant representation |  |   |

## KE6-B11 (twists_and_locs, P2)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-088 | Senegalese twists | Variant representation |  |   |
| KE6-089 | Passion twists | Variant representation |  |   |
| KE6-090 | Marley twists | Variant representation |  |   |

## KE6-B12 (braids, P3)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-080 | French braid | New knowledge collection |  |   |
| KE6-081 | Dutch braid | New knowledge collection |  |   |
| KE6-082 | Fishtail braid | New knowledge collection |  |   |

## KE6-B13 (lifted, P3)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-022 | Faux hawk | New knowledge collection |  |   |
| KE6-023 | Mohawk | New knowledge collection |  |   |
| KE6-025 | Ducktail hairstyle | New knowledge collection |  |   |

## KE6-B14 (medium_and_long_layered, P3)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-066 | Classic shag | New knowledge collection |  |   |
| KE6-075 | Layered mullet | New knowledge collection |  |   |

## KE6-B15 (twists_and_locs, P3)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-087 | Flat twists | New knowledge collection |  |   |
| KE6-091 | Starter locs | New knowledge collection |  |   |

## KE6-B16 (pixie, P3)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-056 | Bixie | New knowledge collection |  |   |

## KE6-B17 (tied_and_arranged, P3)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-098 | French twist | New knowledge collection |  |   |

## KE6-B18 (natural_texture, P4)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-044 | Short natural coils | Variant representation |  |   |
| KE6-049 | Wash-and-go curl arrangement | Supporting record (no new hairstyle) |  |   |
| KE6-050 | Defined twist-out | Supporting record (no new hairstyle) |  |   |

## KE6-B19 (lifted, P4)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-020 | Brushed-up hairstyle | Variant representation |  |   |
| KE6-024 | Spiky hairstyle | Variant representation |  |   |

## KE6-B20 (swept, P4)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-038 | Bro flow | Variant representation |  |   |
| KE6-039 | Wet-look swept-back | Variant representation |  |   |

## KE6-B21 (tied_and_arranged, P4)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-097 | Half-up half-down | Variant representation |  |   |
| KE6-099 | Pinned updo | Variant representation |  |   |

## KE6-B22 (medium_and_long_layered, P4)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-071 | Face-framing layers | Supporting record (no new hairstyle) |  |   |

## KE6-B23 (twists_and_locs, P4)

| Syllabus | Candidate | Action | Related / parent | Research |
| --- | --- | --- | --- | --- |
| KE6-092 | Mature locs | Variant representation |  |   |
