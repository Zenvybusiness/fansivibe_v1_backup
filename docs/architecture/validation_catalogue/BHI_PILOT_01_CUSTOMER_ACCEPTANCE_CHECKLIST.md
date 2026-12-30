# BHI-PILOT-01 — Customer Acceptance Checklist

## Implemented & Verified in Backend / Widget Tests
- [ ] Published product card appears under **Discover** with primary image, title, subtitle.
- [ ] Opening detail page renders full description, specifications, variants, and verified fresh offers (`<=14d`).
- [ ] Tapping color/size `ChoiceChip` updates `_Gallery` strictly to selected variant + shared fallback (never another color's exclusive images).
- [ ] Matching retailer offers filter cleanly to selected variant; stale (`>14d`) offers excluded from live comparisons.
- [ ] Unpublishing or rights takedown immediately suppresses media & renders `DEC-079` unavailable state on saved references.
- [ ] **Save** / **Unsave** and **Ask AI Stylist** context handoff work cleanly.

## Manual Verification Required (Outstanding from WP-02V)
- [ ] **Flutter Web CanvasKit click-through:** Tap each variant chip (`White`, `Navy`, `Olive`), verify gallery switches cleanly, tap retailer link, tap Save & Ask AI Stylist.
- [ ] **Physical Android device QA:** Verify card scrolling, detail layout, image loading, and safe areas on a real Android phone.

## Future Integration Requirements (Not Yet Implemented — Do Not Expect in Pilot-01)
- Automated retailer API/feed price refresh (`WP-05`).
- Multi-retailer automated price comparison UI enhancements (`WP-06`).
- Affiliate redirect links `/v1/offers/{id}/go` (`WP-07`).
