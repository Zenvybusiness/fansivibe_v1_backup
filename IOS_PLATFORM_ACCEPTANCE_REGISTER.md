# iOS Platform Acceptance Register (`FC-05B`)

Date: 2026-12-28 | Host: Linux x86_64 | **`xcodebuild`: unavailable (`NO_XCODE`)**

| Check | Source / Evidence | Status |
|---|---|---|
| Display name & orientations | `ios/Runner/Info.plist`: `Fansivibe`, portrait + landscape | **PASS (static)** |
| Camera & photo descriptions | `NSCameraUsageDescription`, `NSPhotoLibraryUsageDescription` present | **PASS (static)** |
| `NSPhotoLibraryAddUsageDescription` | Mentions *"saves virtual try-on results"* — update copy before App Store submission while external VTON is deferred (`DEC-071`) | **ACTION NEEDED** |
| `NSAppTransportSecurity` | Has `NSAllowsLocalNetworking=true` + `localhost`/`127.0.0.1` `NSTemporaryExceptionAllowsInsecureHTTPLoads=true` — **strip localhost HTTP exceptions for production App Store builds** | **ACTION NEEDED** |
| `PrivacyInfo.xcprivacy` | Requires Xcode 15+ validation on macOS before App Store submission | **NOT VERIFIED** |
| Apple Sign-In (`DEC-072`) | Not required under App Store Guideline 4.8 while no third-party social login (e.g. Google) is enabled | **PASS (policy review)** |
| Xcode compile, signing, simulator & physical iOS QA | Unavailable on Linux host; no Apple developer account/certs | **NOT VERIFIED** |
