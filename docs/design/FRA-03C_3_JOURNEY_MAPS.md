# FRA-03C.3 — Customer journey maps

Solid paths show proposed customer interactions around current capabilities. Boxes labeled **Proposed** identify frontend continuity or feedback to design. Dotted paths show limitations, deferred support or verification dependencies. Actual verification layers are listed in the [journey report](FRA-03C_3_CUSTOMER_JOURNEY_DESIGN.md) and [first-slice spec](FRA-03C_3_OUTFIT_JOURNEY_SPECIFICATION.md).

## Global customer lifecycle

```mermaid
flowchart TD
  Start["Launch and inspect known session"] --> Entry["Entry or restore eligible Home"]
  Entry --> Guest["Explicit guest · local and supported ephemeral scope"]
  Entry --> Auth["Register or sign in"]
  Guest --> Opt["Optional onboarding"]
  Opt --> Manual["Manual choices or skip"]
  Opt --> Photo["Purpose → consent → optional photo"]
  Manual --> Home["Home in correct scope"]
  Photo --> Home
  Auth --> Convert["Explicit conversion choice if applicable"]
  Convert --> Home
  Home --> End["Logout, expiry or account switch"]
  End --> Entry
```

## Five-tab journeys

```mermaid
flowchart LR
  Tabs["Current five-tab shell"] --> H["Home · orient, decide, resume, prepare"]
  Tabs --> D["Discover · browse, compare, budget"]
  Tabs --> S["Stylist · ask, build, improve, assess"]
  Tabs --> W["Wardrobe · add, organize, inspect, use"]
  Tabs --> P["Profile · review, correct, control, revisit"]
  H --> Today["Today's Look or labeled example"]
  D --> Market["Inspiration, products and comparable pricing"]
  S --> Decide["Owned outfit or supported analysis"]
  W --> Clothes["Inventory in owner or local scope"]
  P --> Record["Current profile or historical Saved Look"]
```

## Canonical cross-tab flows

```mermaid
flowchart LR
  Home["Home and Today"] --> Builder["Stylist · canonical Outfit Builder"]
  Home --> Events["Stylist · existing event"]
  Events --> Builder
  Wardrobe["Wardrobe or garment detail"] --> Builder
  Stylist["Stylist"] --> Builder
  Stylist --> Extraction["Wardrobe · Extraction"]
  Stylist --> TryOn["Try-on · existing Home URL"]
  Home --> TryOn
  Stylist --> Assistant["Global Assistant"]
  Floating["Floating Assistant"] --> Assistant
  Builder --> Result["Recommendation"]
  Result -->|explicit Save and View| Profile["Profile · Saved Looks"]
  Stylist -->|review supported field| Editors["Profile · existing editor"]
  Editors --> Return["Proposed · return to task and review before rerun"]
```

## First-slice success

```mermaid
flowchart LR
  W["Wardrobe · read owned inventory"] --> B["Builder · express request"]
  G["Existing garment form"] -->|confirmed save| W
  W --> G
  B --> C["Explicit submit · mounted Compose"]
  C --> R["Actual owned result and evidence"]
  R --> Decide["Choose result, optionally swap"]
  Decide --> Save["Explicit Save · mounted POST"]
  Save --> Confirm["Confirmed success"]
  Confirm --> L["Optional View · Saved Looks"]
  L --> H["Scoped ID · historical details"]
```

## Insufficient wardrobe

```mermaid
flowchart TD
  Submit["Submit valid request"] --> None["Mounted outcome · no eligible complete outfit"]
  None --> Hint["Explain known missing requirement or generic no-result"]
  Hint --> Add["Wardrobe · add or update eligible pieces"]
  Hint --> Edit["Edit request"]
  Add --> Restore["Proposed · restore valid in-memory inputs"]
  Restore --> Edit
  Edit --> Submit
  None -.-> Partial["Deferred · partial essential-slot outfit"]
```

## Alternatives and swap

```mermaid
flowchart TD
  Result["Current recommendation"] --> Alternatives["Alternatives from Compose"]
  Alternatives -->|choose| Result
  Alternatives -->|close without change| Result
  Result --> Slot["Select slot → existing Candidates lookup"]
  Slot --> Choose["Choose eligible owned replacement"]
  Slot -->|empty, error or close| Result
  Choose --> Swap["Mounted Swap recomputes evidence"]
  Swap -->|success, selected slot changes| Result
  Swap -->|failure, original remains| Slot
```

## Save and reopen

```mermaid
flowchart TD
  Rec["Current selected recommendation"] --> Save["Explicit Save · owner scope"]
  Save -->|confirmed| Done["Saved · optional View"]
  Save -->|response uncertain| Check["Proposed · check library before retry"]
  Save -->|confirmed failure| Rec
  Done --> L["Profile · Saved Looks"]
  Check --> L
  Fresh["Fresh owner sign-in"] --> L
  L --> ID["Existing scoped ID detail"]
  ID -->|valid owner record| Hist["Historical pieces, evidence and version"]
  ID -->|missing or different owner| Unavailable["Generic unavailable → library"]
```

## Authentication interruption

```mermaid
flowchart TD
  Intent["Owner action or protected destination"] --> Gate["Explain sign-in"]
  Gate -->|cancel| Caller["Return to caller or Entry"]
  Gate -->|sign in| Token["Validate session and owner scope"]
  Token -->|invalid or stale target| Safe["Safe task parent"]
  Token -->|eligible context| Review["Restore safe view and customer intent"]
  Review --> Action["Customer explicitly acts again"]
  Gate -.-> Verify["Verify browser pending intent and account switch"]
```

## Discovery budget

```mermaid
flowchart TD
  Discover["Discover · Budget"] --> Scope["Choose INR item cap or outfit subtotal cap"]
  Scope --> Read["Existing filter and source prices"]
  Read -->|complete comparable INR prices| Eligible["Eligible item or catalog acquisition subtotal"]
  Read -->|unknown or mixed currency| Label["Show source limits, exclude from cap-qualified claims"]
  Read -->|owned pieces| Owned["Label owned, exclude from catalog acquisition cost"]
  Read -->|no eligible results| Reset["Edit cap or reset filters"]
  Eligible --> Retail["Optional retailer link"]
  Retail --> Return["Proposed · return with in-session filters"]
```

## Appearance assessment and correction

```mermaid
flowchart TD
  Start["Supported appearance task"] --> Choice["Explain purpose and available manual options"]
  Choice --> Manual["Existing Profile manual editor where supported"]
  Choice --> Consent["Explicit photo consent and permission"]
  Consent -->|decline or deny| Manual
  Consent --> Analyze["Explicit submit · existing supported analysis"]
  Analyze -->|unusable photo| Retake["Retake or leave"]
  Analyze --> Result["Accepted photo · attribute-by-attribute evidence"]
  Result --> Limited["Estimated or unknown, show limitations"]
  Result --> Correct["Explicit acceptance/correction where supported"]
  Manual --> Correct
  Correct --> Owner["Confirmed owner value or explicit clear"]
  Result -.-> Future["Governed guidance and accuracy claims excluded"]
```

## Error and cancellation recovery

```mermaid
flowchart TD
  Task["Active task"] --> Invalid["Invalid input → keep values and fix field"]
  Task --> Transport["Failed read/processing → retry or return"]
  Task --> Stale["Stale context → reload scoped ID or restart"]
  Task --> Cancel["Back, Close, Escape or gesture"]
  Cancel --> Dirty{"Dirty edits?"}
  Dirty -->|yes| Confirm["Stay or discard"]
  Dirty -->|no| Return["Return and restore focus"]
  Confirm -->|stay| Task
  Confirm -->|discard| Return
  Transport --> Return
  Cancel -.-> Safety["Suppress late view updates and stop active camera"]
```
