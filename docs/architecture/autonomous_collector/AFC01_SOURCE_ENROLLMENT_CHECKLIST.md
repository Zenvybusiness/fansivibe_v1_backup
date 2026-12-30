# AFC-01 — Source Enrollment & Brand Outreach Checklist

**Date:** 2026-12-30  
**Security rule:** **Never paste passwords, API keys, or OAuth secrets in chat.** Store approved credentials strictly in `~/.config/fansivibe/catalogue-pilot.env` (`0600`).

## 1. Check Your Existing Amazon Associates Account
1. Sign in to **Amazon.in Associates Central**.
2. Check **Account Status** (must be active; general rule: 3 qualifying sales within initial 180 days).
3. Open **Tools → Creators API** (successor to PA-API 5.0, uses **OAuth 2.0**):
   - If you have **≥10 qualifying sales in the last 30 days**, request Creators API credentials and store key names locally (`AMAZON_CREATORS_CLIENT_ID`, `AMAZON_CREATORS_CLIENT_SECRET`, `AMAZON_PARTNER_TAG`).
   - If **<10 sales/30 days**, API calls return `AssociateNotEligible` (`403`) — use manual SiteStripe links only.
4. Confirm image rules: **never download/rehost Amazon product images into R2** without explicit license.

## 2. Enroll Admitad India (Recommended #1 Autonomous Feed)
1. Register at **`https://www.admitad.com/`** as an India publisher (add Fansivibe website/app details).
2. Apply to official **Myntra**, **AJIO**, and **Flipkart** campaigns.
3. Once approved, open **Tools → Product Feeds** and download/copy the **CSV / XML** feed URL.
4. Check each program's image usage & caching terms before any R2 storage.

## 3. Enroll Cuelinks (Fallback Link Layer)
1. Register at **`https://www.cuelinks.com/`**.
2. Save API token locally (`CUELINKS_API_KEY`) for v3 campaign discovery & link conversion.

## 4. Direct Indian D2C Brand Outreach Template (Cleanest Image Rights)
> **Subject:** Partnership Request — Featuring [Brand Name] Shirts on Fansivibe (No Cost, Direct Link-Back)  
> Hi [Name], we're building **Fansivibe**, an AI-assisted men's styling app in India. We'd love to feature [Brand Name] shirts with direct links to your store (zero listing fee). Could you share: (1) an authorized product feed/catalogue (CSV/JSON/Shopify catalog), (2) written permission to display and store product images + thumbnails with full attribution to [Brand Name], and (3) a contact email for updates or instant takedown requests? Thank you — Founder, Fansivibe.
