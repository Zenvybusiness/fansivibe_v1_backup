# D2.2 Remaining Face Intelligence Limitations

## 1. Policy Blockers (`APP-01..04`)

- `APP-01`: True forehead/hairline extraction unsupported.
- `APP-02`: Anatomical cheekbone width unsupported.
- `APP-03`: Experimental MediaPipe `facial_profile` proxies pending EXT-07 validation.
- `APP-04`: Detailed facial geometry scoring/ranking deferred.

## 2. Knowledge & Evidence Blockers

- All FFO face-related K6 rules (`rule-hair-fringe-brow-coverage`, `rule-grooming-facial-visual-effects`, `rule-hair-crown-side-volume`, `rule-hair-face-framing-layer-endpoint`, `rule-eyewear-*`) remain `draft` with `provenance.confidence: null`.
- `KE5` has 0 standalone canonical face entities; KP4 R1 linked-completion route awaits founder approval.
- No production `TrustAnchor` or verified receipt bundle is configured; all 7 K8–K14 production gates remain `None`.

## 3. Eyewear & Accessory Boundary (Task O)

- `rule-eyewear-dispensing-fit`, `rule-eyewear-rim-geometry`, `rule-eyewear-rim-prominence`, and `rule-eyewear-visible-bridge-lines` remain `draft` (`entity_kind: "accessory"`).
- Physical eyewear sizing, bridge contact, side length, cheek clearance, and optical prescription fitting are **not** inferred from facial descriptors and remain deferred to **D3** and **KE9C**.
