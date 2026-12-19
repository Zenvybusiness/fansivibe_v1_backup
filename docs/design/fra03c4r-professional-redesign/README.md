# Fansivibe customer-facing redesign

[Visual overview board](previews/overview.png) · [Visual review](VISUAL_REVIEW.md) · [Feature preservation](FEATURE_PRESERVATION.md)

Launch the offline prototype from any directory:

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory "/home/tony/projects/fansivibe_v1_backup/docs/design/fra03c4r-professional-redesign"
```

Open [the prototype on localhost](http://127.0.0.1:8765/). The [component gallery](http://127.0.0.1:8765/#system) uses the same styles and controls. The prototype also opens directly from [index.html](index.html) in a local browser. Data is synthetic and stored in memory. Refresh resets the example. No API, credentials, customer data, photo upload, analytics, or external media requests are involved.

Start in Wardrobe, filter a category and open a garment, then build with it or add another piece. Describe an outfit or use the four controls. Select an alternative, replace one garment, save, and open the historical look from Profile. In Discover, try Style Battles, Dream Outfit and the INR cap. Use the header scenario control to try a guest, empty wardrobe or first-launch view.

## Latest prototype revision

The palette uses forest green, sage and cream. Home brings the three core styling actions to the foreground, with Today’s Look rationale, example weather, a Try on entry, date planning and an illustrative style streak. Discover retains three tabs and puts catalog cards first. Wardrobe offers camera or file selection with a local photo preview and optional manual entry. Try-on remains an availability preview.

[Today’s Look detail](previews/todays-look-390.png)

[Light ivory and gold comparison](http://127.0.0.1:8765/?palette=light-gold#home) · [Mobile comparison board](previews/light-gold-overview.png). The default palette is available at the regular prototype URL.

## Screenshot gallery

| Screen | Mobile | Desktop |
|---|---|---|
| Home | [390](previews/final-home-390.png) | [1280](previews/final-home-1280.png) |
| Discover | [390](previews/final-discover-390.png) | [1280](previews/final-discover-1280.png) |
| Stylist | [390](previews/final-stylist-390.png) | [1280](previews/final-stylist-1280.png) |
| Wardrobe | [390](previews/final-wardrobe-390.png) | [1280](previews/final-wardrobe-1280.png) |
| Profile | [390](previews/final-profile-390.png) | [1280](previews/final-profile-1280.png) |
| Recommendation | [390](previews/final-result-390.png) | [1280](previews/final-result-1280.png) |
| Outfit Builder | [390](previews/builder-390.png) | |
| Component gallery | | [1280](previews/design-system-1280.png) |

Editorial photos are existing repository assets. `media/garments.png` is an original generated sheet of synthetic garment photos, displayed as individual tiles with CSS. Inter and Noto Serif are existing repository assets.
