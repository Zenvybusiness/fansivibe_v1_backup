# FRA-03C.4 — Visual inspection and refinement

## Inspection method

Opened the ten C.1 screenshots in a contact sheet to inspect the actual existing 390px and 1280px entry surfaces. Rendered an initial pass of Recommendation, garment detail and Stylist in installed Brave with a temporary browser profile. Inspected the screenshots at actual width, then revised the designs. Rendered all 109 final presentations via the same browser at 320, 390, 600, 900 or 1280 CSS px, one device pixel per CSS pixel. Checked viewport and content widths, image loading and gallery preview selection. Visually reviewed representatives of the mobile and desktop overview, Builder, recommendation, wardrobe, swap and uncertain save. Exported 24 final PNG previews and retained three first-pass PNGs.

Gallery previews use fixed-width frames. Standalone links reflow to the reader's actual window. Browser startup in the shell sandbox failed, so the local rendering used approved execution outside it. The gallery was opened from disk with existing assets, no external image or font dependencies.

## Findings and changes

Severity describes desk-review impact. High makes the primary task hard to complete, medium weakens hierarchy or comprehension, and low adds visual friction.

| Finding | Severity | First render | Refined design |
|---|---|---|---|
| Save crowded by mobile bottom navigation | High | At 390px Save began around y=728 and sat at the bottom-bar boundary after the evidence block. | Positioned Save directly below the owned composition. It starts around y=494 at 390px and y=509 at 320px. Evidence and secondary actions stay together below. [Before](wireframes/fra03c4/previews/before-outfit-mobile.png) · [After](wireframes/fra03c4/previews/outfit-mobile.png) |
| Detail image used part of an empty two-up grid | Medium | The lone garment was cropped into half the available image column on wide detail. | Applied a single-item image frame and kept the known attributes and actions alongside it. [Before](wireframes/fra03c4/previews/before-garment-desktop.png) · [After](wireframes/fra03c4/previews/after-garment-desktop.png) |
| Hero photo led the Stylist task shelf | Medium | Build began around y=634 on the 390px rendering, and the next intent was close to the fold. | Placed the task name and action first and shortened the image. Build begins around y=372 and the next task section is visible on the same screen. [Before](wireframes/fra03c4/previews/before-stylist-mobile.png) · [After](wireframes/fra03c4/previews/after-stylist-mobile.png) |
| Illustrative images can be mistaken for owned media | High if adopted in production | The image-led recommendation depends on prominent provenance to distinguish the editorial reference. | Retained it for comparison. Recommend isolated, named garment pieces in the actual result. [Recommended desktop](wireframes/fra03c4/previews/outfit-desktop.png) |
| Inventory and error actions can lose hierarchy | Medium | Equal visual emphasis slows the choice between Edit, Add and Build. Uncertain Save can encourage a duplicate attempt. | Filled primary action changes with the state. Uncertain Save leads to checking the library. [Wardrobe](wireframes/fra03c4/previews/wardrobe-mobile.png) · [Uncertain Save](wireframes/fra03c4/previews/uncertain-save-mobile.png) |

## Results and open review items

- Browser layout checks found **zero horizontal overflow** after comparing document scroll width with the layout viewport's client width. Default scrollbars reduce usable width in some views. Vertical scrolling remains intentional. The open gallery confirmed selection of the intended 390px swap frame.
- The 320px result retains the primary action and five labels. At 600px the inventory reflows into three columns and retains bottom navigation. At 900px the same task uses a side rail. At 1280px the recommendation shows owned pieces beside context and evidence. The desktop Discover editorial entry is intentionally tall, with lower content groups reached through the scrollable frame. Review whether its media height suits repeat browsing. [320px](wireframes/fra03c4/previews/outfit-320.png) · [600px](wireframes/fra03c4/previews/wardrobe-600.png) · [900px](wireframes/fra03c4/previews/wardrobe-900.png).
- The gallery demonstrates focus styles, labeled navigation, semantic HTML and explicit close controls. Actual screen-reader announcements, native touch target behavior, overlay focus trap/restore, soft keyboard, text scaling and reduced-motion handling still require verification in the implemented product.
- Current screenshots are static visual evidence. They cover neither customer usability nor browser-to-backend success. Scroll within the gallery to inspect content below cropped PNG viewport edges. Real asset availability, consent, synthetic-to-real copy checks and V06 runtime gaps carry forward.
