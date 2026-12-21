# Outfit Builder live acceptance

The blank results page was reproduced after a successful compose response.
The generation screen passed candidate snapshots to a route expecting full
candidates. Snapshots lack candidate metadata including `id` and `occasion`.
The route now receives serialized candidates with their original save snapshots.

An isolated PostgreSQL database and a newly registered account were used.
Four photo-bearing wardrobe records and one additional replacement record were
created through the real media and wardrobe APIs. The photo storage adapter was
the repository's local test adapter, served on loopback. The photographs came
from existing project assets and were uploaded to this test account. No
production user data or external storage was used. The recommendation engine
and database were real.

- Compose returned HTTP 200 with three candidates, both with and without an anchor.
- The live browser displayed the generated results and switched looks.
- Pin feedback and the required-anchor protection were observed.
- Replacement preview returned HTTP 200 from the swap endpoint and confirmation
  updated the displayed garment. A second run confirmed thumbnails remained
  visible after the swap.
- Save returned HTTP 201. Wear logging displayed the recorded confirmation.
- Try On opened the photo entry screen. The handoff passes the selected component
  IDs in `garmentIds`; image submission and final try-on rendering were not tested.
- A simulated browser transport failure displayed the themed error and back
navigation preserved the selected preferences and anchor. The subsequent
request succeeded. HTTP error and retry behavior are also covered by focused tests.

The generation screenshot was captured while the real compose response was
  delayed in the browser. The request subsequently continued to the backend.

Screenshots at 390 × 844 are [generation](screen2_finding_combinations_390x844.png),
[results](screen3_your_outfit_390x844.png), and
[replacement](live_replace_preview_390x844.png),
[confirmed swap](live_replacement_confirmed_390x844.png), and
[network error](live_network_error_390x844.png).

Outfit Builder analysis passed. The final focused suites passed 80 tests.
Project-wide analysis reported four existing issues in Wardrobe files.
The isolated full-suite run reported 2,552 passed, 88 failed and 4 skipped.
It preceded the final swap thumbnail recovery refinement. Failures included
Home, Profile and scan tests, plus a screenshot-writing test in the temporary
copy. The focused suites were rerun after the refinement.

## Request and response evidence

A direct authenticated `POST /v1/outfits/compose` used the following payload.

```json
{"occasion":"office","mood":"classic","fit":"tailored","colorPalette":"neutral","query":"An outfit for work","limit":3}
```

The response was HTTP 200 with three candidates. In the photo-backed test run
their component counts were 4, 4 and 3. A second request with
`requiredItemIds` containing the owned shirt ID also returned HTTP 200 and
three candidates. The browser sent its selected preferences and anchor to the
same endpoint. Account IDs, tokens and signed image URLs are omitted here.
