# DA-04B Customer Signal Contract

**Review date:** 2026-12-31 · **scope:** existing user, behavior, feedback and decision contracts; synthetic verification only.

| Signal | Existing representation and path | Meaning / boundary |
|---|---|---|
| Explicit preference, dislike, exclusion, correction | Authenticated profile update → versioned `UserState.preferences`; `style_preferences.merge_preferences` validates existing canonical vocabulary and records provenance. Omitted groups persist; empty/null clears the named group. | Customer-authored and protected. Contradictory selections are rejected. Explicit dislikes/exclusions do not get replaced by weaker behavior. Hair/beard and other appearance corrections are separately stored profile facts. |
| Temporary interest | Existing request/task context in `RequestContext` and feature inputs. | Request-scoped, not written as a durable preference. |
| Discovery view/click/save/unsave | `POST /v1/discovery/events` → owner or guest-scoped `DiscoveryEvent`, event ID idempotency, timestamp and metadata validation. Supported: product impression/click/save/unsave, look selection, offer click. | An impression/click is exposure only. A product save is an observation, not a confirmed preference. `look_save` and `product_dismiss` event types are deferred. |
| Repeated saves → preference suggestion | Existing `/v1/users/me/preference-suggestions` reads the owner's recent active product favorite transitions and current product attributes. Existing pilot requires 3 distinct targets within 90 days; GET is read-only. | Inferred candidate suggestion, not an automatic User Model update. It can be explicitly accepted or dismissed through the review route. No calibrated confidence or signal weights are defined. |
| Recommendation feedback | `POST /v1/feedback` → `feedback_events`; owner-scoped target check and required idempotency key. Rating and optional free-text reason persist. | Explicit reaction to a target. Reader/evaluator currently interprets rating; no supported reason taxonomy is present and the evidence projection omits the raw reason. Do not derive a durable preference from one reaction. |
| Saved hairstyle/beard/look | Existing owned `SavedLooks` record, with `source_context` and snapshot; read by `BehavioralEvidenceReader`. | Saved item is an observation. It does not assert preference for every component. Discovery `look_save` event is unsupported; saving through the saved-look API remains a separate path. |
| Wardrobe/outfit use | Existing owner-scoped wardrobe wear groups and item records. | Repeated wear is observational evidence only. It is not explicit approval or liking of each outfit component. |
| Alternative request and explicit outcome | No supported discovery event for an alternative request. Separate voluntary style action/outcome contracts exist for specific plans/actions, with target authorization and correction/withdrawal controls. | Not a generic recommendation outcome stream. Do not infer acceptance from a click or save, and do not treat unrelated outcomes as feedback on a candidate. |
| Global knowledge feedback | No customer-event path writes FFO knowledge. | Customer events cannot approve, promote, or rewrite global knowledge. |

## Preference interpretation and privacy

- `LearningControls` stores enabled/cutoff state in the existing owner profile and respects privacy controls. Resetting evidence advances a cutoff so old evidence cannot replay; it does not erase the underlying event ledger or explicit preferences.
- Missing or undated evidence is not assumed fresh for a cutoff. Existing source time and record time stay separate. Out-of-order arrival is not treated as a new preference; consumers use event timestamps and deduplicate by source identity.
- Existing APIs require authenticated owner scope for profile, feedback, saved-look and learning controls. Discovery supports an isolated guest session or authenticated owner, never both. Readers query by owner and reject foreign evidence.
- Existing account deletion cascades user events. Behavioral evidence has a 90-day retention policy; explicit preferences and saved looks have separate lifecycles. No appearance photograph is needed for behavioral preference learning.
- No medical, protected or other unsupported personal attributes are inferred. No automatic model retraining or global-rule mutation exists in this path.
