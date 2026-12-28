# Physical Device & Accessibility Test Plan (`FC-05C` / `FC-05D`)

Date: 2026-12-28 | Local widget regression preserved: **`8/8 PASS`** (`home_accessibility_regression_test.dart` + `as08_r8_ui_polish_test.dart`).

*Execute on physical Android + iOS hardware once available (`FDR-08`):*
1. **Camera & Media (`J23`):** grant, deny, permanently deny → settings prompt, cancel, invalid/oversized image, slow processing, background/resume mid-upload, offline retry, duplicate-tap prevention, wardrobe save, media delete.
2. **TalkBack (Android) & VoiceOver (iOS):** traverse all 5 tabs (`Home`, `Discover`, `AI Stylist`, `My Looks`, `Me`) + key modals (Today's Look, Build Outfit, Scan My Outfit, Wardrobe, Privacy Controls). Verify semantic labels, icon-only buttons, selected states, form validation errors, loading/error announcements, and focus order.
3. **Text Scale & Viewport:** verify `1.0x`, `1.75x`, and `2.0x` on small phone (`320–360dp`) and standard phone (`390–412dp`) with zero clipping/overflow.
4. **Auth & Network:** cold launch, background/resume, token expiry/refresh, offline banner & recovery, Android hardware back button, iOS swipe-back gesture.
