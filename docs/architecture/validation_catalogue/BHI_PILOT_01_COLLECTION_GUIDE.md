# BHI-PILOT-01 — API-Free Real Product Collection Guide

## Five Pilot Slots (Zero Invented Data)
| # | Slot | Code | Category / Subcategory | M3 Ref Candidate | Customer Template |
|---|---|---|---|---|---|
| 1 | Oxford shirt | `FV-CLO-SH-001` | Clothing / Shirts | `term-oxford-shirt` | `clothing` |
| 2 | Chinos | `FV-CLO-TR-001` | Clothing / Trousers and chinos | `garment:chinos` | `clothing` |
| 3 | Sneakers | `FV-FOO-SN-001` | Footwear / Sneakers | `footwear:minimal-white-sneaker` | `footwear` |
| 4 | Wristwatch | `FV-ACC-WA-001` | Accessories / Watches | `accessory:minimal-dress-watch` | `accessory` |
| 5 | Grooming product | `FV-BEA-GR-001` | Beard and grooming / Grooming products and tools | `grooming:beard-trimmer` | `grooming_product` |

## Step-by-Step Founder Workflow (Approved Content Studio)
1. Start local stack: `bash backend/scripts/start_admin_studio.sh` *(run `docker start fansivibe-vc03-postgres16` after host reboot)*.
2. Open **`http://127.0.0.1:4173`** and sign in as **`founder`**.
3. Fill one template from `pilot_01_templates/` with **verified facts only**, go to **Bulk Import**, paste JSON → click **Dry-Run Validate** → **Import as Drafts**.
4. Open **Advanced Management → Match Review Queue** to resolve any `POSSIBLE_MATCH` / `CONFLICT` candidates.
5. Open the draft in **Products** (`01 — IDENTITY`..`06 — FASHION INTELLIGENCE`):
   - Upload authorized images in **`02 — VISUAL CONTENT`**, assign each to its exact variant or `Shared product gallery`, enter source evidence, confirm usage rights.
   - Verify variants (`04`) and manual HTTPS retailer links + INR price + today's date (`05`, 14-day TTL).
6. Click **`Preview`** → switch variants to confirm zero image bleed → click **`Submit & Publish`**.
7. Stop cleanly with **`Ctrl+C`**.
