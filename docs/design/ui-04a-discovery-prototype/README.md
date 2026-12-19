# UI-04A / D01.1 · Discovery 2.0 mobile prototype

Discovery leads with visual references and keeps categories, collections, search, and filters on a single browse screen. Details open the exact linked references and offer optional guidance and practical next steps. The prototype uses a separate Flutter target with a session-only catalogue and saved state. The existing application entry point and Discover branch continue to run the production experience.

## Run locally

From `newproject/flutter_application_1`, using the repository's Flutter SDK and installed dependencies:

    flutter run -d chrome --target=tool/ui04a_discovery.dart
    flutter build web --no-pub --no-web-resources-cdn --target=tool/ui04a_discovery.dart
    flutter run -d <android-device-id> --target=tool/ui04a_discovery.dart

For an offline Android debug build, run the following from the Flutter app's android directory:

    ./gradlew --offline :app:assembleDebug -Ptarget=tool/ui04a_discovery.dart

Web review options include ?category=hair, ?mode=for-you, ?sample=limited, ?search=low-maintenance+haircut, ?entry=interview-ready, ?view=saved, ?state=loading, and ?state=error. These options belong to the standalone review target. Review on Chrome at 320–430 logical pixels, or run on an Android device or emulator with ADB access and the Android SDK. The prototype requires no credentials or backend configuration. The sample profile and its wardrobe use illustrative data. Saved bookmarks and barber references reset when the prototype session ends.

## Rendered mobile evidence

![Discovery 2.0 mobile prototype overview](overview.jpg)

- [All eight categories and both modes](browse.jpg)
- [Nine detail templates](details.jpg)
- [Search, filters, Saved, barber, outfit recreation, guidance and system states](journeys.jpg)
- [320, 360, 390, 412 and 430 logical pixels](phone-widths.jpg)
- [Previous Flutter Discover, approved reference and UI-04A](reference-comparison.jpg)
- [39 individual captures](screens/) · [Full Look to linked hairstyle](screens/full-look-linked-hair.png) · [Gallery after advancing](screens/hair-gallery.png)

The first Flutter Web pass checked landing density, the narrow category strip, save control prominence, and actionable content in the hairstyle detail. It exposed a weak crop in the spotlight and a missing-image block among the first two references. Refinement added a human-worn editorial and a flat lay that match the highlighted outfit, a second French crop reference, and a distinct photo for the low taper. The next visual pass checked image crop, typography, the selected-mode contrast, card image-to-copy proportions, gallery controls and sheet action placement across the phone widths. The category and collection strips remain horizontally scrollable on small phones. The Web captures show Flutter widgets, synthetic state and generated reference photography alongside existing Fansivibe editorial assets.

## Catalogue and journeys

| Category | Entries | Representative interaction and detail screenshot |
| --- | ---: | --- |
| [Hair](screens/hair.png) | 12 | Textured French Crop, separate reference gallery, variations, barber instructions, copy and save · [Detail](screens/detail-hair.png) |
| [Outfits](screens/outfits.png) | 8 | Effortless Refinement, human-worn and flat-lay gallery, exact components and sample-wardrobe recreation · [Detail](screens/detail-outfits.png) |
| [Beard](screens/beard.png) | 6 | Short Boxed Beard, cheek and neckline guidance, density limits, trimming reference · [Detail](screens/detail-beard.png) |
| [Grooming](screens/grooming.png) | 6 | Separate routine and generic [product detail](screens/detail-product.png), ordered steps and linked cleanser reference · [Detail](screens/detail-routine.png) |
| [Full Looks](screens/full-looks.png) | 5 | Interview Ready, preparation checklist, six linked appearance components and occasion-preserving Stylist preview · [Detail](screens/detail-full-look.png) |
| [Clothing](screens/clothing.png) | 8 | Garment attributes, fit and care, related outfits and similar pieces · [Detail](screens/detail-clothing.png) |
| [Footwear](screens/footwear.png) | 6 | Material, closure and fit checks, matching trousers and outfits · [Detail](screens/detail-footwear.png) |
| [Accessories](screens/accessories.png) | 6 | Watch, eyewear, jewellery, bag, belt and headwear details with subtype-specific attributes · [Detail](screens/detail-accessories.png) |

Trending features Effortless Refinement and uses the defined editorial sequence. For You features Interview Ready based on Avery's sample interview goal and reorders eligible local results using the sample palette, hair texture, maintenance preference and wardrobe. The limited-information profile keeps the editorial spotlight and order. Exact search selections take priority. Filters combine values with OR inside each dimension and AND across dimensions. Filters with no available values explain the gap. Collection, query, mode, filters and the page scroll survive detail navigation.

The four existing Discovery tools are accessible from the header. The existing Style Battles, Dream Outfit and Budget widgets run through an offline repository, and Shop Looks takes the reviewer to the local clothing references. The recreation preview distinguishes matching owned items, similar owned items, missing essentials, optional components and substitutions. Stylist sheets carry stable entity ID, selected variation when applicable, intention, occasion and origin. Preferences, potential compatibility and practical feasibility appear separately.

## Integration map for a later stage

| Area | Future connection |
| --- | --- |
| Discovery APIs | Map approved browse, search and relationship views onto existing typed feed contracts after verifying category and filter coverage. |
| FFO and knowledge | Publish validated knowledge IDs and source evidence through existing eligibility checks. Keep reference images and purchasable products distinct. |
| User Model | Read scoped confirmed preferences and separately labeled appearance evidence with authorization. Keep uncertainty and missing information visible. |
| Decision Intelligence and AI Stylist | Preserve the tested handoff fields and invoke approved orchestration only after consumer and authorization checks. |
| Wardrobe and Saved | Resolve owned records and save authoritatively using the existing owner-scoped services. Keep inspiration and actual wardrobe ownership distinct. |
| Image and product providers | Add approved asset attribution, verified provider identity, supported currency, and real offer availability. Enable buy actions only for eligible verified offers. |

The prototype makes no live offer, price, availability, diagnosis or compatibility-score claims. Some knowledge entries have an explicit missing-image or missing-notes state. Android device rendering, native system back, clipboard and hardware accessibility await an authorized device. Assets generated for the prototype are illustrative and bundled as three compressed reference sheets and one complete-look photograph. Existing image assets retain their repository provenance.

## Files and skills

- Entry point and shell wiring in [tool/ui04a_discovery.dart](../../../newproject/flutter_application_1/tool/ui04a_discovery.dart)
- Typed data, session, ranking, interaction views and visual references in [tool/discovery_prototype](../../../newproject/flutter_application_1/tool/discovery_prototype/)
- [Prototype tests](../../../newproject/flutter_application_1/test/discovery_prototype_test.dart), four UI-04A WebP assets in the existing Flutter asset directory, and this evidence folder

Skills applied were frontend-design, design-system, ux-heuristics, mobile-native, flutter-expert, flutter-build-responsive-layout, gestures, animation-systems, flutter-add-widget-test, workflow-progress-screenshots and ImageGen.

## Verification

- **13 prototype tests passed.** They cover 57 unique IDs, valid relationship targets, local language search, multi-select filtering, ranking precedence, session saves, gallery navigation, variations, barber copy, exact linked outfit and Full Look components, recreation selections, contextual Stylist handoff, See All, limited-information mode, recovery, and five phone widths with 125% text scaling.
- **419 production tests passed and 8 baseline Discover tests failed.** The selection matches UI-03 and excludes the new prototype tests. No new production failure identity appeared.
- Flutter Web and the offline prototype Android debug build succeeded. Static analysis reported the existing unnecessary import in the production saved-looks screen. ADB showed no devices and Flutter found no emulators.
- After the spotlight refinement, all 13 focused tests passed again, scoped Dart analysis was clean, and Flutter Web rebuilt successfully. Fresh 390 px browser renders verified Trending, the interview spotlight in For You, and the limited-information fallback. Android build evidence predates this refinement.
- Web capture checked rendered screens and semantic labels, including opening Filters, saving and reopening a reference, opening barber and recreation sheets, preserving Interview context in the Stylist preview, opening the exact Full Look hairstyle, and advancing its reference gallery. The clipboard assertion used Flutter's mocked platform channel. Native clipboard and system navigation remain pending.

The eight pre-existing failures belong to production Discover. Their assertions concern established For You's PERSONAL EDIT header, Discovery Edit's battle skip/repeat behavior, unknown and foreign price exclusion, Dream Outfit save-to-budget handoff, Dream Outfit accessory and incomplete-state coverage, and the unified Discover tests for wishlist/ranking copy, curated-versus-measured labels, and Digital Atelier card proportions. They are relevant to a future production integration pass. The isolated prototype exercises its own ranking, evidence labels, card geometry and local interactions.
