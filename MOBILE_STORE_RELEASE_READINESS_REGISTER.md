# Mobile Store Release Readiness Register (`FC-05H`)

Date: 2026-12-28 | **Store Release Acceptance: `NOT VERIFIED` (no developer accounts, signing keys, or store uploads)**

| Requirement | Google Play | Apple App Store | Status |
|---|---|---|---|
| Application ID / Bundle ID | `com.fansivibe.fansivibe` (confirm final ID) | `$(PRODUCT_BUNDLE_IDENTIFIER)` (confirm final ID) | **PENDING confirmation** |
| Release signing & certs | Keystore + `REQUIRE_RELEASE_SIGNING=true` | Apple Dev account + provisioning + Xcode | **BLOCKED (no credentials)** |
| Build artifacts | Debug APK PASS; signed release AAB pending | No macOS/Xcode build yet | **PARTIAL / NOT VERIFIED** |
| Auth policy (`DEC-072`) | Email/password supported | Guideline 4.8: Apple Sign-In **not** required while no 3rd-party social login is active | **PASS (email/password only)** |
| Account deletion | In-app `DELETE /v1/users/me` (`204`) + public web URL required | In-app account deletion (`204`) verified locally | **PARTIAL (web URL needed)** |
| Privacy disclosures | Data Safety form + Privacy Policy URL | App Privacy nutrition label + `PrivacyInfo.xcprivacy` | **BLOCKED (`FDR-11`)** |
| Permissions copy | `CAMERA`, `READ_MEDIA_IMAGES` (no audio/location) | Update `NSPhotoLibraryAddUsageDescription` (remove VTON copy) & strip localhost ATS exceptions | **ACTION NEEDED (iOS)** |
| Screenshots, rating & review notes | Demo reviewer account + screenshots | Demo reviewer account + screenshots | **NOT STARTED** |
