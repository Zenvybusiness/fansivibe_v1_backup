# FRA-02C.4 — Currency, Pricing and Affordability Integrity

12 December 2026 · QC-03 · [DEC-046](../../DECISIONS.md#dec-046--currency-and-affordability-qc-03) · [Quality contract review](FRA-02C_QUALITY_CONTRACT_REVIEW.md#qc-03--discover-currency-and-subtotal-contract)

## Approved behavior and root causes

The existing INR budgets retain inclusive boundaries. Purchase subtotals require comparable prices for every catalog component. Owned garments require no catalog spend and carry no acquisition price or currency. Dream Outfit remains illustrative.

The assembler emitted a null currency for owned-only results while CompleteLookSchema required a string. A direct baseline serialization probe raised `currency: string_type`. The assembler's internal ranking amount sums known prices, so exposing it as a purchase subtotal could claim a partial amount was the total. Product and slot response mapping, canonical catalog insertion, and Amazon/Rainforest decoding used INR when the source did not supply one. Offer insertion converted a missing amount to zero. Flutter Complete Look decoding converted an absent total to zero and some constructors inferred INR.

## Field inventory and corrections

| Surface | Producer and data type | Customer and budget semantics |
|---|---|---|
| Source payload price, currency | Amazon listing or Rainforest response, independently optional amount and code. Fixture records that provide INR still do so explicitly. | Normalizer validates the amount and normalizes the code. Missing survives. An explicit zero survives. |
| products and product_observations price/currency | Normalized numeric amount and nullable code. Primary source refreshes the canonical pair together. Observations retain raw provenance and independent nulls. | Price and currency predicates determine item budget eligibility. A new amount does not borrow an earlier source currency. |
| retailer_offers and price history | Existing store requires a numeric amount and explicit code. New incomplete observations create no priced offer and deactivate a previously priced offer until the source supplies a complete pair. | Price history retains prior verified pairs, including explicit zero. A currency-only change records history. No historical backfill or migration. |
| For You price/currency | Canonical catalog amount and currency, independently nullable. | Flutter uses actual source units, labels amounts without currency, and labels unknown amounts. Item budget requests remain explicitly INR. |
| Complete Looks slot price/currency | Canonical pair for catalog slots. Wardrobe adapter emits null for both. | Flutter renders OWNED and ignores old acquisition values when decoding owned slots. |
| Complete Looks totalCatalogPrice/currency | Nullable subtotal of comparable catalog purchases. With no purchases the amount is 0 and currency null, alongside catalogItemCount 0. | Flutter preserves null, shows “Subtotal unavailable” for incomplete totals, and displays “No new catalog items” for owned-only. Internal ranking and tie-break calculations are unchanged. |
| Trend price | Discovery trend evidence includes relative price change. Legacy priceInr is now populated only with explicitly INR source data. | Trend observations and compatibility scores do not establish affordability. |
| Temporary cap | Numeric user input in INR. Individual search tests each price. Outfit-subtotal search checks a catalog-only set with top, bottom and footwear, known INR amounts and an agreeing subtotal. | No preference write. A mixed wardrobe/catalog look can have a valid general feed purchase subtotal and still be outside the catalog-only Budget Discovery activity. Fees and delivery remain excluded. |
| Dream Outfit and history | The Dream Outfit is illustrative. Saved contracts are unchanged. | No purchase or price claim for the draft. Historical records are not rewritten. |

The uncapped Complete Looks candidate query still preselects items with known amounts. It can show a missing-currency listing with an unavailable subtotal. The serializer also handles an incomplete assembler input. Existing different-known-currency outfit exclusion, INR cap eligibility, score weights, owner restrictions, and fixture/evidence gates are preserved.

## Before and after

| Case | Baseline | Verified after |
|---|---|---|
| Owned-only | Explicit null currency failed schema validation. Wardrobe item mapping supplied zero and INR. | Mounted Complete Looks returned 200 with zero required catalog spend, no subtotal currency, and null slot amount/code. |
| Mixed owned/catalog | Owned slot used 0 and INR. | The INR 4,500 catalog component sets the purchase subtotal. Owned price and currency are null. Cap 4,500 admits it and 4,499 excludes it. |
| Catalog-only INR | Existing comparator used INR 2,500 plus 3,000. | Mounted regression keeps INR 5,500 and catalog-only metadata. |
| Missing amount | Offer insertion could fabricate zero. Flutter defaulted a missing subtotal to zero. | DTO keeps null. Guarded ingestion stores the unknown amount and withdraws a formerly priced offer while keeping history. Exact-cap API probe excludes the unknown-price product. |
| Unknown currency | Adapter and response could substitute INR. | Mounted uncapped mixed look preserves a known amount without a currency, withholds subtotal, and fails capped eligibility. SQL ingestion creates no offer on an incomplete pair. |
| Explicit zero | Could be indistinguishable from fabricated offer zero. | Mounted INR zero and guarded zero-INR offer retain zero. |
| Mixed currencies | Existing exclusion of two distinct known codes. | Existing regression retained. A USD-only acquisition subtotal remains USD in the generic feed and is excluded by INR budget. |
| Dream Outfit | Illustrative draft and separate budget search. | Scoped regression passed with the same boundary. |

The two pre-change Flutter suites had **58 passes and two failures**. At the baseline locations, `discover_unified_api_test.dart:276` (“handles partial slot assignments and null breakdowns”) expected INR but decoded an empty code. `discover_unified_widgets_test.dart:536` (“renders API recommendations and complete look with fixture disclaimers”) expected “OWNED (₹0)”. There was no authenticated pre-change browser recording for each row. The baseline evidence includes these tests, the direct Pydantic probe, the preceding quality review and the inspected implementation.

## Verification commands and results

From the Flutter app root, the temporary wrapper invoked the cached Flutter SDK tool with analytics disabled. The sandbox initially denied socket bind, so final Flutter tests used local loopback permission.

```sh
/tmp/qc03-flutter test --no-pub --reporter expanded test/discover_unified_api_test.dart test/discover_unified_widgets_test.dart
/tmp/qc03-flutter test --no-pub --reporter expanded test/discover_unified_api_test.dart test/discover_unified_widgets_test.dart test/discovery_edit_test.dart test/discover_product_offers_test.dart test/outfit_score_test.dart test/outfit_occasion_explanation_test.dart
dart --suppress-analytics analyze lib/features/discover test/discover_unified_api_test.dart test/discover_unified_widgets_test.dart
/tmp/qc03-flutter build web --no-pub --no-web-resources-cdn --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18262 --output=/tmp/qc03-web
```

**79 Flutter tests passed**, scoped analysis had no issues, and web built. QC-01 and QC-02 had focused Flutter coverage. Backend verification included QC-01 and the guarded FRA-02B mounted journey for Compose, Swap, save/reload and ownership. Existing Discovery tests cover loading, empty and error behavior, paging, fixture provenance, inclusive budget selection, and ordering.

From the repository root the wrapper ran the existing database guard and executed `pytest -q --tb=short -ra -p no:cacheprovider --basetemp=/tmp/qc03-pytest`. It used the existing protected disposable credential in process and disabled dotenv, LLM, reasoning and vision for the test run.

```sh
/tmp/qc03-backend-run backend/tests/test_discovery_api.py backend/tests/test_complete_looks.py backend/tests/test_discovery_search.py backend/tests/test_multi_retailer_offers.py backend/tests/test_product_offers_api.py backend/tests/test_amazon_product_adapter.py backend/tests/test_d4_normalization_identity.py backend/tests/test_qc01_occasion_explanation.py backend/tests/test_fra02b_customer_journey.py backend/tests/test_guest_ephemeral_adapters.py backend/tests/test_candidate_filters.py -k 'not migration and not downgrade'
```

**179 backend tests passed**, one migration/downgrade test deselected. The guard verified restricted TCP and the application engine at the approved localhost 55432 disposable target, revision **0042**. All **38 public table counts** matched, including zero synthetic users, wardrobe, catalog, offer and collection rows. The guarded fixture used the existing migration and cleanup workflow.

## Browser verification


The real compiled app ran in headless Brave on loopback against FastAPI and the guarded disposable database. The browser signed in through Flutter, navigated to Discover, and received 200 for Discovery Trending, Looks and other authenticated reads. Two attempts to reach the For You pricing surface did not generate browser requests to For You, Complete Looks or the budget-filtered endpoints. Browser render probes found none of the synthetic item titles, owned-only label, missing-price label or INR 350 amount. The run's Python portion used the same mounted application and verified the seeded owned-only, mixed and exact-cap cases with 200 responses. Those requests were API-driven. The browser probe passing its login/navigation assertions does not establish a complete pricing journey. Database counts matched after both browser attempts.

```sh
FANSIVIBE_CORS_ORIGINS='["http://127.0.0.1:18263"]' /tmp/qc03-backend-run -s /tmp/test_qc03_browser.py
```

## Files and remaining verification

- Backend: `app/api/routers/discovery.py`, `app/api/routers/trending.py`, `app/api/schemas/discovery.py`, `app/domain/services/outfit_compatibility.py`, `app/infrastructure/db/repositories.py`, and `app/infrastructure/external/amazon_source.py`.
- Flutter: `features/discover/data/discover_models.dart`, `features/discover/domain/discovery_edit.dart`, and `features/discover/presentation/widgets/existing_user_for_you_widgets.dart`.
- Tests: `test_complete_looks.py`, `test_discovery_api.py`, `test_multi_retailer_offers.py`, `discover_unified_api_test.dart`, and `discover_unified_widgets_test.dart`. Project status and DEC-046 were updated. Temporary test harnesses and the browser build are outside the checkout. Skill used: flutter-add-widget-test.

QC-03 is implemented with passing scoped regression and guarded mounted verification. Full browser-driven pricing and affordability remain open coverage, and historical records stay untouched. FRA-02C.5 requires separate authorization.
