# WD-UI-02 visual review

Status: **partial refinement; founder review required**. The three overview PNGs are individual state references. The two large boards are composite concepts; their small panels do not specify exact dimensions or every state. The committed merge at `dafe77e` also contains unresolved markers in a Profile source file, so an application-shell capture cannot compile without a separate Profile integration correction.

## References inspected

- `docs/design/wardrobe/approved/01_overview/01_overview_new_user.png`
- `docs/design/wardrobe/approved/01_overview/02_overview_partial_data.png`
- `docs/design/wardrobe/approved/01_overview/03_overview_returning_user.png`
- `docs/design/wardrobe/approved/a_large_composite_ui_design_board_for_a_fashion_wa.png` (complete Wardrobe board)
- `docs/design/wardrobe/approved/a_large_composite_design_board_a_clean_cream_and.png` (components and dialogs board)
- `01_overview/wardrobe_design_references (1).zip` README, Wardrobe decisions, `WD_D5_RECONCILIATION.md`, and `WD_UI_01_B_REVIEW.md`.

## Screen comparison

All before images are in `docs/validation/wardrobe_ui_01_b/`; all new 2x pixel captures are in `docs/validation/wardrobe_ui_02/`. The capture harness uses a 390 dp phone, with 1500 dp expanded captures for Overview, My clothes, and Add clothes. It mounts Wardrobe screens without the application navigation shell.

| Screen | Before → after captures | Finding and result |
| --- | --- | --- |
| Overview, no clothes | `01-overview-new-full.png` → `01-overview-new-full.png` | Hero preview and vertical spacing were too tall; generic example labels and tall action cards differed from the approved composition. Preview aspect, labels, headline, scan icon, category sizing, compact action treatment, and getting-started tile refined. At 390 dp action cards use one column to keep text legible; the reference's two columns remain at wider widths. Illustrations remain less realistic than reference photographs. |
| Overview, partial | `02-overview-partial-full.png` → `02-overview-partial-full.png` | Missing slots now name the required piece and show a bordered target. They still use a solid border rather than the reference's dashed border. Collection and actions share the same adaptive layout as other states. |
| Overview, returning | `03-overview-returning-full.png` → `03-overview-returning-full.png` | Recorded garment names and actual eligibility retained. Insight entry is now a card. The live wear summary remains a separate grounded card rather than the combined statistic block shown in the concept. |
| My clothes | `04-my-clothes-full.png` → `04-my-clothes-full.png` | Existing two-column 65/35 garment grid, search, filters, sorting, favorites, and real counts retained. Category labels no longer truncate as early. Representative illustrations remain visually simpler than the board's photographed garments. |
| Add clothes | `05-add-clothes-full.png` → `05-add-clothes-full.png` | AI entry, description, manual controls and primary save retained. Scan section and embedded form gaps reduced. Brown remains unavailable in the current taxonomy and is disclosed by the UI. |
| Describe clothes | `06-describe-clothes.png` → `06-describe-clothes.png` | Detected cards lacked garment previews. Added category and color illustrations while retaining unknown attributes, correction, removal and explicit confirmation. |
| Extraction review / inspection | `07-extraction-review.png`, `08-extraction-inspection.png` → same names | Existing selection, inspect/edit and anchored save flow retained. The review fixture contains one candidate; the board illustrates two. The inspection copy truthfully identifies crop and segmentation limits. No exact layout change made from the ambiguous composite. |
| Garment details | `09-garment-details.png` → same name | Existing large image well, attributes, favorite, edit, styling, wear and delete controls retained. The fixture uses an illustration because no user photo is available. |
| Match my clothes | `10-match-my-clothes.png` → same name | Existing search, category filters and selection sheet retained. The board's full-screen concept differs from the implemented sheet; changing that navigation requires a separately approved decision. |
| Studio, empty / populated | `11-studio-empty.png`, `12-studio-populated.png` → same names | Existing context, required anchors, replacement/removal, evaluation and save behavior retained. Context controls and populated slots occupy more vertical space than the composite concept. |
| Recreate / occasion / saved | `13-recreate.png`–`15-saved-outfits.png` → same names | Existing provenance, six occasions and historical snapshot flows retained. The composite does not define exact details for all these screens. |
| Insights | `16-insights.png` → same name | Grounded counts and recorded-wear language retained. Current screen is text and bars; the board's ring chart and statistic tiles have not been reproduced. No unrecorded wear is presented as proof of never worn. |
| Dialogs and sheets | No dedicated before/after capture | Existing correction, deletion, wear, filter and sort behavior was preserved. The component board is conceptual; exact dialog parity and screenshot coverage remain open. |

## Preservation and verification

- Local pre-edit checkpoint: `WD_UI_02_LOCAL_CHECKPOINT.zip` (17 affected files, ZIP content checked against the recorded SHA-256 manifest). Keep local and out of commits.
- Resolved committed merge markers only in `wardrobe_screen.dart` and `wardrobe_widgets.dart`, choosing the Wardrobe side for conflicting blocks and preserving non-conflicting source. Replaced two missing older dashboard helper calls with Material icon buttons. No API, repository, backend, database, model, taxonomy, routing architecture, or other tab was changed.
- `wardrobe_ui_02_render_test.dart` captures 21 images and checks 320, 360, 390, 430 and 480 dp at 1.3x text scale. The synthetic empty-user wear fixture now returns no wear history.
- 41 targeted tests across seven suites passed, covering the render harness, D2–D5, Add clothes and garment details. `flutter analyze` on seven changed Wardrobe files/tests found zero errors and warnings; two pre-existing style infos in `wardrobe_d2_test.dart`. `git diff --check` passed.
- Protected Profile source has no working-tree diff. The committed `saved_look_details_screen.dart` still has unresolved merge markers. `CURRENT_STATE.md` also has committed markers. This prevents the full application-shell test from compiling; neither file was resolved here.

## Remaining release blockers and decisions

1. Resolve the committed Profile source merge conflict through the Profile integration workflow, then run the full application-shell and navigation capture. No Profile work was changed in this batch.
2. Founder review of the remaining differences: photorealistic reference garment imagery versus honest fallback illustrations, the 390 dp one-column styling actions, solid partial slot borders, separate wear summary, the matching sheet versus full-screen concept, Studio density, and insight visualization.
3. Add dedicated dialog and sheet captures and native-device acceptance after the shell compiles. The current fixture screenshots are useful visual checks, not production or native-device acceptance.
4. Brown is unsupported by the current backend color taxonomy. No silent mapping was introduced.

## Changed files

`newproject/flutter_application_1/lib/features/wardrobe/presentation/{add_wardrobe_category_screen.dart,add_wardrobe_item_screen.dart,describe_clothes_screen.dart,wardrobe_overview.dart,wardrobe_screen.dart,widgets/wardrobe_presentation.dart,widgets/wardrobe_widgets.dart}`; `newproject/flutter_application_1/test/{wardrobe_d2_test.dart,wardrobe_ui_02_render_test.dart}`; this review; `CURRENT_STATE.md`; new screenshots in `docs/validation/wardrobe_ui_02/`.
