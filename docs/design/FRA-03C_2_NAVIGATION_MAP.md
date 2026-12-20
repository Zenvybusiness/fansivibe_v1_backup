# FRA-03C.2 — Fansivibe navigation maps

The [information architecture report](FRA-03C_2_INFORMATION_ARCHITECTURE.md#7-complete-current-destination-inventory) lists all declared paths, payloads and verification layers. Boxes below group screens that share a task. Arrows in proposed diagrams describe intended navigation. Implementation status and data authority are in the inventory.

## Current implementation

The global map shows customer flow through top-level routes. The onboarding URLs are separate root declarations in GoRouter.

```mermaid
flowchart TD
  Launch["/splash"] --> Entry["/entry"]
  Entry -->|Explicit guest| Shell["Indexed tab shell"]
  Entry --> Auth["/sign-in or /create-account"]
  Entry --> Vibe["/onboarding/vibe"]
  Vibe --> Cam["/onboarding/camera-permission"]
  Cam --> Cap["/onboarding/photo-capture"]
  Cap --> Analyze["/onboarding/analysis"]
  Analyze --> Result["/onboarding/result"]
  Result --> Account["/onboarding/account"]
  Auth --> Shell
  Account --> Shell
  Shell --> Ask["/assistant · global and guest accessible"]
  Shell -. "Existing reasoning entry, guest blocked" .-> Reason["/reasoning · governed actions"]
```

The five current branches below account for 38 URLs. Indented chains reflect router parentage.

```mermaid
flowchart LR
  Shell["Flutter bottom tab shell"] --> H["Home · /home"]
  Shell --> D["Discover · /discover"]
  Shell --> S["Stylist · /stylist"]
  Shell --> W["Wardrobe · /wardrobe"]
  Shell --> P["Profile · /profile"]
  H --> HD["Daily Outfit · daily-outfit"]
  H --> HT["Try-on · try-on"]
  D --> DD["Look Details · look-details"]
  S --> SS["Outfit Scan → Processing → Analysis"]
  S --> SB["Outfit Builder → Generation → Recommendation"]
  S --> SH["Hairstyle → Processing → Result → Details"]
  S --> SG["Grooming → Processing → Result → Details"]
  S --> SE["Events"]
  SE --> SEA["Add"]
  SE --> SED["Details"]
  SE --> SEE["Edit"]
  S --> SR["Analysis History → Details"]
  W --> WC["Add Category"]
  W --> WA["Add Item · add/edit form"]
  W --> WI["Item Details"]
  W --> WX["Extraction"]
  P --> PP["Preferences"]
  P --> PL["Saved Looks → Details by URL ID"]
  P --> PB["Subscription"]
  P --> PS["Support"]
  P --> PT["Settings"]
```

Current in-screen destinations include Discovery filters, offers and editorial modes, Builder candidate and swap actions, photo/candidate intake sheets, Profile editors, conversion and destructive-action confirmations. The [overlay inventory](FRA-03C_2_INFORMATION_ARCHITECTURE.md#in-screen-destinations-and-overlays) identifies their source call sites.

## Proposed customer structure

Conceptual ownership is shown below. The physical route structure above can remain in place.

```mermaid
flowchart LR
  Shell["Five customer responsibilities"] --> H["Home · Personal direction"]
  Shell --> D["Discovery · Explore possibilities"]
  Shell --> S["AI Stylist · Solve a problem"]
  Shell --> W["Wardrobe · Manage and use owned clothes"]
  Shell --> P["Profile · Understand and control"]
  H --> H1["Today's Look · relevant next action · actionable resume"]
  H --> H2["Upcoming events · insights · contextual shortcuts"]
  D --> D1["For You · Trending · search and filters"]
  D --> D2["Editorial/style exploration · Style Battles · Dream Outfit"]
  D --> D3["Products and offers · Complete Looks · Budget"]
  S --> S1["Ask Stylist · Build an outfit · Outfit Scan and improvement"]
  S --> S2["Hairstyle · grooming/beard · supported appearance tools"]
  S --> S3["Events · Try-on · Analysis History"]
  W --> W1["Inventory · category/search/filter/sort · insights"]
  W --> W2["Details · add/edit · photo import and extraction"]
  W --> W3["Build Outfit contextual entry"]
  P --> P1["Identity · current appearance · Style DNA · corrections and clears"]
  P --> P2["Preferences · goals · lifestyle and constraints · Saved Looks"]
  P --> P3["Learning and privacy · account · settings · support · subscription"]
```

## Canonical ownership and cross-tab movement

Solid arrows describe proposed in-app shortcuts or directed handoffs. The existing URL is retained where shown. A return goes to the launcher when safe context is still available, or to the destination's parent on a fresh link.

```mermaid
flowchart LR
  H["Home"] --> HD["Today · Home"]
  H -->|valid resume| R["Task's current canonical step"]
  H -->|event object| E["Events / details · Stylist"]
  H --> B["Outfit Builder · Stylist"]
  H --> T["Try-on · Stylist, existing /home/try-on"]
  D["Discovery"] --> Offers["Products / Offers · Discovery"]
  D --> CL["Complete Looks · Discovery"]
  D --> Budget["Budget · Discovery"]
  S["Stylist"] --> B
  S --> A["Ask Stylist · global /assistant"]
  Global["Global floating entry"] --> A
  S --> X["Extraction · Wardrobe, /wardrobe/extraction"]
  S --> T
  S --> HP["Hairstyle / Grooming / Appearance run · Stylist"]
  S -->|owned input needed| W["Wardrobe"]
  S -->|review relevant personal fact| P["Profile"]
  W -->|optional owned item| B
  W --> X
  E -->|request context| B
  P --> PE["Appearance and preference editors · Profile"]
  P --> L["Saved Looks · Profile"]
  B --> Rec["Recommendation · Stylist"]
  Rec --> C["Candidate selection · Recommendation"]
  Rec --> Swap["Slot swap · Recommendation"]
  Rec -->|explicit Save then optional view| L
  L --> LD["Saved Look detail · owner-scoped URL ID"]
```

## Guest and owner boundaries

```mermaid
flowchart TD
  Entry["Entry or protected-link redirect"] -->|Continue without account| G["Explicit guest"]
  Entry -->|Sign in| U["Authenticated session"]
  G --> Browse["Five-tab browsing and supported catalog"]
  G --> Local["Supported local state"]
  G --> Ephemeral["Supported ephemeral runs with consent"]
  G -->|owner action selected| Gate["Explain sign-in and allow cancellation"]
  Gate -->|cancel| G
  Gate -->|sign in| U
  U --> Choice["Explicit guest conversion choice when applicable"]
  Choice --> Return["Revalidate identity and safe pending destination"]
  Return --> Owner["Owner-scoped reads and writes"]
  U -->|existing scoped session| Owner
  Owner -->|logout or expiry| Entry
  E["Governed guidance · eligibility and release separate"]
```

The shared shell affords guest browsing. Server authorization and action-level checks still control protected data, analysis and persistence. Governed guidance stays outside the proposed available task tree.

## First-slice screen hierarchy

```mermaid
flowchart LR
  W["Wardrobe landing / inventory"] --> Detail["Garment details"]
  W --> Edit["Add category / Add garment"]
  Detail --> Edit
  Edit -->|successful save| W
  W --> Builder["Outfit Builder"]
  Detail -->|optional owned ID| Builder
  Builder -->|owner request| Gen["Generate / Compose"]
  Gen -->|eligible complete outfit| Rec["Recommendation"]
  Gen -->|insufficient eligible items| W
  Gen -->|recoverable failure| Builder
  Rec --> Cand["Alternatives and selection"]
  Cand --> Rec
  Rec --> Swap["Slot swap"]
  Swap --> Rec
  Rec --> Save["Explicit Save"]
  Save -->|failure or cancel| Rec
  Save -->|success and optional View| Lib["Profile · Saved Looks"]
  Lib --> Hist["Historical result detail · scoped ID"]
  Hist --> Lib
```

The mounted engine supplies the outfit, evidence and compatibility. Saved detail uses historical provenance and the existing owner boundary. Browser transaction completion remains an acceptance step.

## Current and proposed navigation surface

| Scope | Observed today | Proposed for review |
|---|---|---|
| Primary shell | Labeled bottom bar at 390 and 1280; stateful branches | Keep the same five responsibilities and evaluate a wide rail/sidebar |
| Try-on | Physical Home route, also launched from Stylist | Primary Stylist task with contextual Home shortcut |
| Extraction | Physical Wardrobe route, also launched from Stylist | Primary Wardrobe intake with relevant Stylist shortcut |
| Builder and Saved Looks | One Builder tree and one scoped library | Use existing destinations consistently across all entry points, with clear return |
| Assistant | Global route with multiple launches | One Stylist capability with global and contextual entry |
| Refresh | Many details and results expect in-memory extras | Provide safe task restart or existing scoped hydration; review browser history |
