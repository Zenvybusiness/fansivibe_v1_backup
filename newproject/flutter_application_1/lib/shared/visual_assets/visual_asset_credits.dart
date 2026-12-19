/// Provenance, attribution, and rights-clearance registry for AS08 visual assets.
///
/// Attribution satisfies CC BY / CC BY-SA copyright terms, which is tracked
/// separately from model/publicity-rights, trademark, and commercial clearance.
class VisualAssetCredit {
  const VisualAssetCredit({
    required this.id,
    required this.assetPath,
    required this.creator,
    required this.originalSource,
    required this.exactLicense,
    required this.requiredAttribution,
    required this.sourceLink,
    required this.licenseUrl,
    required this.copyrightLicenceStatus,
    required this.attributionCompliance,
    required this.modelPublicityRightsStatus,
    required this.trademarkConcerns,
    required this.commercialReleaseSuitability,
  });

  final String id;
  final String assetPath;
  final String creator;
  final String originalSource;
  final String exactLicense;
  final String requiredAttribution;
  final String sourceLink;
  final String licenseUrl;
  final String copyrightLicenceStatus;
  final String attributionCompliance;
  final String modelPublicityRightsStatus;
  final String trademarkConcerns;
  final String commercialReleaseSuitability;

  bool get requiresAttribution =>
      exactLicense.startsWith('CC BY') || exactLicense.contains('First-party');

  bool get isProductionCleared =>
      commercialReleaseSuitability != 'not_production_cleared';
}

abstract final class VisualAssetCreditsRegistry {
  static const List<VisualAssetCredit> entries = [
    VisualAssetCredit(
      id: 'beard_clean_shaven',
      assetPath: 'assets/images/beard/beard_clean_shaven.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'beard_light_stubble',
      assetPath: 'assets/images/beard/beard_light_stubble.jpg',
      creator: 'Bobak Ha\'Eri',
      originalSource:
          'Wikimedia Commons (File:2017-0717-Big12MD-BakerMayfield.jpg)',
      exactLicense: 'CC BY 3.0',
      requiredAttribution: 'Credit Bobak Ha\'Eri under CC BY 3.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:2017-0717-Big12MD-BakerMayfield.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/3.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_heavy_stubble',
      assetPath: 'assets/images/beard/beard_heavy_stubble.jpg',
      creator: 'Sandro Halank, Wikimedia Commons',
      originalSource:
          'Wikimedia Commons (File:2018-11-21 Kristaps Mauriņš by Sandro Halank.jpg)',
      exactLicense: 'CC BY-SA 4.0',
      requiredAttribution:
          'Credit Sandro Halank, Wikimedia Commons under CC BY-SA 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:2018-11-21_Kristaps_Mauri%C5%86%C5%A1_by_Sandro_Halank.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_short_boxed',
      assetPath: 'assets/images/beard/beard_short_boxed.jpg',
      creator: 'Bobak Ha\'Eri',
      originalSource:
          'Wikimedia Commons (File:2018-0717-Big12MD-WillGrier.jpg)',
      exactLicense: 'CC BY 3.0',
      requiredAttribution: 'Credit Bobak Ha\'Eri under CC BY 3.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:2018-0717-Big12MD-WillGrier.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/3.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_corporate',
      assetPath: 'assets/images/beard/beard_corporate.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'beard_full',
      assetPath: 'assets/images/beard/beard_full.jpg',
      creator: 'Alex Sheldon slavewire',
      originalSource:
          'Wikimedia Commons (File:Man with long hair and beard (Unsplash).jpg)',
      exactLicense: 'CC0',
      requiredAttribution: 'None (CC0 / Public Domain)',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Man_with_long_hair_and_beard_(Unsplash).jpg',
      licenseUrl: 'http://creativecommons.org/publicdomain/zero/1.0/deed.en',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'none_required_cc0_or_pd',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_goatee',
      assetPath: 'assets/images/beard/beard_goatee.jpg',
      creator: 'Rynio55',
      originalSource: 'Wikimedia Commons (File:1.Anthony Hickey.jpg)',
      exactLicense: 'CC BY-SA 4.0',
      requiredAttribution: 'Credit Rynio55 under CC BY-SA 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:1.Anthony_Hickey.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_van_dyke',
      assetPath: 'assets/images/beard/beard_van_dyke.jpg',
      creator: 'Angela George',
      originalSource: 'Wikimedia Commons (File:JohnnyDeppApr2011.jpg)',
      exactLicense: 'CC BY-SA 3.0',
      requiredAttribution: 'Credit Angela George under CC BY-SA 3.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:JohnnyDeppApr2011.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_balbo',
      assetPath: 'assets/images/beard/beard_balbo.jpg',
      creator: 'brett jordan',
      originalSource: 'Wikimedia Commons (File:Brook Jordan, 04-12-11.jpg)',
      exactLicense: 'CC BY 2.0',
      requiredAttribution: 'Credit brett jordan under CC BY 2.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Brook_Jordan,_04-12-11.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/2.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_extended_goatee',
      assetPath: 'assets/images/beard/beard_extended_goatee.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'beard_natural',
      assetPath: 'assets/images/beard/beard_natural.jpg',
      creator: 'Nik Konietzny',
      originalSource: 'Wikimedia Commons (File:001-20190108- NK29398-2.jpg)',
      exactLicense: 'CC BY-SA 4.0',
      requiredAttribution: 'Credit Nik Konietzny under CC BY-SA 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:001-20190108-_NK29398-2.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_moustache',
      assetPath: 'assets/images/beard/beard_moustache.jpg',
      creator: 'Pedro Ribeiro Simões from Lisboa, Portugal',
      originalSource:
          'Wikimedia Commons (File:Portrait of a man with a great mustache (4733232527).jpg)',
      exactLicense: 'CC BY 2.0',
      requiredAttribution:
          'Credit Pedro Ribeiro Simões from Lisboa, Portugal under CC BY 2.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Portrait_of_a_man_with_a_great_mustache_(4733232527).jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/2.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_short_boxed_side',
      assetPath: 'assets/images/beard/beard_short_boxed_side.jpg',
      creator: 'Gkbediako',
      originalSource:
          'Wikimedia Commons (File:A Ghanaian Barber trimming a beard.jpg)',
      exactLicense: 'CC BY-SA 4.0',
      requiredAttribution: 'Credit Gkbediako under CC BY-SA 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:A_Ghanaian_Barber_trimming_a_beard.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_full_side',
      assetPath: 'assets/images/beard/beard_full_side.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'skin_cleansing',
      assetPath: 'assets/images/grooming/skin_cleansing.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'skin_moisturizing',
      assetPath: 'assets/images/grooming/skin_moisturizing.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'skin_sunscreen',
      assetPath: 'assets/images/grooming/skin_sunscreen.jpg',
      creator: 'Missvain',
      originalSource:
          'Wikimedia Commons (File:Daylogic Sheer Touch SPF 30 Sunscreen - Sarah Stierch.jpg)',
      exactLicense: 'CC BY 4.0',
      requiredAttribution: 'Credit Missvain under CC BY 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Daylogic_Sheer_Touch_SPF_30_Sunscreen_-_Sarah_Stierch.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'unresolved_third_party_branding_visible',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'skin_exfoliation',
      assetPath: 'assets/images/grooming/skin_exfoliation.jpg',
      creator: 'Samsg',
      originalSource:
          'Wikimedia Commons (File:Men\'s Skin Care - Men\'s Botanics Face Scrub.jpg)',
      exactLicense: 'CC BY-SA 4.0',
      requiredAttribution: 'Credit Samsg under CC BY-SA 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Men%27s_Skin_Care_-_Men%27s_Botanics_Face_Scrub.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'unresolved_third_party_branding_visible',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'skin_routine',
      assetPath: 'assets/images/grooming/skin_routine.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'beard_washing',
      assetPath: 'assets/images/grooming/beard_washing.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'beard_conditioning',
      assetPath: 'assets/images/grooming/beard_conditioning.jpg',
      creator: 'Nan Palmero from San Antonio, TX, USA',
      originalSource:
          'Wikimedia Commons (File:Shaving Brush and Beard Oil (2015-03-26 13.29.30 by Nan Palmer).jpg)',
      exactLicense: 'CC BY 2.0',
      requiredAttribution:
          'Credit Nan Palmero from San Antonio, TX, USA under CC BY 2.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Shaving_Brush_and_Beard_Oil_(2015-03-26_13.29.30_by_Nan_Palmer).jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/2.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'unresolved_third_party_branding_visible',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_oil',
      assetPath: 'assets/images/grooming/beard_oil.jpg',
      creator: 'Tools of Men',
      originalSource: 'Wikimedia Commons (File:Beard Oil and Brush.jpg)',
      exactLicense: 'CC BY 2.0',
      requiredAttribution: 'Credit Tools of Men under CC BY 2.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Beard_Oil_and_Brush.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/2.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'unresolved_third_party_branding_visible',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_brushing',
      assetPath: 'assets/images/grooming/beard_brushing.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'beard_trimming',
      assetPath: 'assets/images/grooming/beard_trimming.jpg',
      creator: 'Alvinategyeka',
      originalSource:
          'Wikimedia Commons (File:Barbershop Ritual 07 Beard Trimming.jpg)',
      exactLicense: 'CC0',
      requiredAttribution: 'None (CC0 / Public Domain)',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Barbershop_Ritual_07_Beard_Trimming.jpg',
      licenseUrl: 'http://creativecommons.org/publicdomain/zero/1.0/deed.en',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'none_required_cc0_or_pd',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'beard_lines',
      assetPath: 'assets/images/grooming/beard_lines.jpg',
      creator: 'Gkbediako',
      originalSource:
          'Wikimedia Commons (File:A Ghanaian Barber trims a beard.jpg)',
      exactLicense: 'CC BY-SA 4.0',
      requiredAttribution: 'Credit Gkbediako under CC BY-SA 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:A_Ghanaian_Barber_trims_a_beard.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'hair_washing',
      assetPath: 'assets/images/grooming/hair_washing.jpg',
      creator: 'Knites',
      originalSource: 'Wikimedia Commons (File:A basic of shampoo.jpg)',
      exactLicense: 'CC0',
      requiredAttribution: 'None (CC0 / Public Domain)',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:A_basic_of_shampoo.jpg',
      licenseUrl: 'http://creativecommons.org/publicdomain/zero/1.0/deed.en',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'none_required_cc0_or_pd',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'cleared_cc0_or_pd',
    ),
    VisualAssetCredit(
      id: 'hair_conditioning',
      assetPath: 'assets/images/grooming/hair_conditioning.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'hair_scalp',
      assetPath: 'assets/images/grooming/hair_scalp.jpg',
      creator: 'geehairimages',
      originalSource:
          'Wikimedia Commons (File:Best Ways to Wash Your Hair - 50888163892.jpg)',
      exactLicense: 'CC BY 2.0',
      requiredAttribution: 'Credit geehairimages under CC BY 2.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Best_Ways_to_Wash_Your_Hair_-_50888163892.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/2.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'cleared_with_attribution',
    ),
    VisualAssetCredit(
      id: 'hair_styling',
      assetPath: 'assets/images/grooming/hair_styling.jpg',
      creator: 'Nenad Stojkovic',
      originalSource:
          'Wikimedia Commons (File:Young men with trendy haircut at barber shop.jpg)',
      exactLicense: 'CC BY 2.0',
      requiredAttribution: 'Credit Nenad Stojkovic under CC BY 2.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Young_men_with_trendy_haircut_at_barber_shop.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/2.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'unresolved_no_model_release_on_file',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'tool_trimmer',
      assetPath: 'assets/images/grooming/tool_trimmer.jpg',
      creator: 'Jacek Halicki',
      originalSource: 'Wikimedia Commons (File:2023 Trymer.jpg)',
      exactLicense: 'CC BY-SA 4.0',
      requiredAttribution: 'Credit Jacek Halicki under CC BY-SA 4.0',
      sourceLink: 'https://commons.wikimedia.org/wiki/File:2023_Trymer.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'unresolved_third_party_branding_visible',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'tool_comb_brush',
      assetPath: 'assets/images/grooming/tool_comb_brush.jpg',
      creator: 'Mith',
      originalSource: 'Wikimedia Commons (File:Brosse à cheveux.JPG)',
      exactLicense: 'CC BY-SA 3.0',
      requiredAttribution: 'Credit Mith under CC BY-SA 3.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Brosse_%C3%A0_cheveux.JPG',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'cleared_with_attribution',
    ),
    VisualAssetCredit(
      id: 'tool_cleanser',
      assetPath: 'assets/images/grooming/tool_cleanser.jpg',
      creator: 'Corn cheese',
      originalSource: 'Wikimedia Commons (File:Exfoliating face scrub.jpg)',
      exactLicense: 'CC BY 4.0',
      requiredAttribution: 'Credit Corn cheese under CC BY 4.0',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:Exfoliating_face_scrub.jpg',
      licenseUrl: 'https://creativecommons.org/licenses/by/4.0',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'unresolved_third_party_branding_visible',
      commercialReleaseSuitability: 'not_production_cleared',
    ),
    VisualAssetCredit(
      id: 'tool_moisturizer',
      assetPath: 'assets/images/grooming/tool_moisturizer.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'tool_beard_oil',
      assetPath: 'assets/images/grooming/tool_beard_oil.jpg',
      creator: 'Fansivibe (first-party AI-generated editorial example)',
      originalSource: 'Fansivibe Nano Banana imagegen (2026-12-19)',
      exactLicense: 'First-party generated (AI editorial example)',
      requiredAttribution:
          'AI-generated editorial example (Fansivibe first-party)',
      sourceLink: 'https://fansivibe.app/assets/generated',
      licenseUrl: '',
      copyrightLicenceStatus: 'first_party_generated',
      attributionCompliance: 'satisfied_ai_editorial_label',
      modelPublicityRightsStatus: 'no_identifiable_person_synthetic_subject',
      trademarkConcerns: 'none_unbranded',
      commercialReleaseSuitability: 'cleared_with_ai_editorial_disclosure',
    ),
    VisualAssetCredit(
      id: 'tool_towel',
      assetPath: 'assets/images/grooming/tool_towel.jpg',
      creator: 'User:Mattes',
      originalSource:
          'Wikimedia Commons (File:SeaDream II — Towels in the bathroom.JPG)',
      exactLicense: 'CC BY 2.0 de',
      requiredAttribution: 'Credit User:Mattes under CC BY 2.0 de',
      sourceLink:
          'https://commons.wikimedia.org/wiki/File:SeaDream_II_%E2%80%94_Towels_in_the_bathroom.JPG',
      licenseUrl: 'https://creativecommons.org/licenses/by/2.0/de/deed.en',
      copyrightLicenceStatus: 'open_license_verified',
      attributionCompliance: 'required_and_displayed_in_app_credits',
      modelPublicityRightsStatus: 'not_applicable_product_or_tool',
      trademarkConcerns: 'none_noted',
      commercialReleaseSuitability: 'cleared_with_attribution',
    ),
  ];

  static List<VisualAssetCredit> get attributionRequired =>
      entries.where((e) => e.requiresAttribution).toList(growable: false);

  static VisualAssetCredit? byAssetPath(String assetPath) {
    for (final entry in entries) {
      if (entry.assetPath == assetPath) return entry;
    }
    return null;
  }
}
