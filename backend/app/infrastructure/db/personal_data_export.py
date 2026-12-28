"""Owner-only export, using one PostgreSQL statement for a consistent snapshot.

Explicit column lists prevent new internal columns silently entering exports.
No session credentials, worker leases, signed media URLs or provider errors.
"""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, literal, select
from sqlalchemy.dialects.postgresql import JSONB

from app.api.errors import not_found
from app.infrastructure.db.models import Base


FIELDS = {
    "users": "id auth_provider auth_subject display_name created_at updated_at",
    "user_state": "user_id style_profile preferences flags version updated_at",
    "analysis_runs": "id user_id run_type status engine_version knowledge_version result created_at completed_at",
    "scan_stylist_context": "run_id user_id answers version created_at updated_at",
    "saved_looks": "id user_id look_id title source_context snapshot source_run_id created_at",
    "learning_signals": "id user_id signal_type label context occurred_at",
    "feedback_events": "id user_id target_look_id target_saved_look_id rating reason occurred_at",
    "activity_days": "id user_id day styled summary occurred_at",
    "style_journey_weekly_snapshots": "id user_id week_start week_end timezone style_score base_points wardrobe_points saved_points styled_days_count signals_count aggregation_policy recorded_at",
    "wardrobe_items": "id user_id name category_id color_id material_id is_favorite fit fit_confidence attributes secondary_categories created_at updated_at",
    "wardrobe_wear_events": "id user_id wardrobe_item_id worn_at wear_group_id created_at",
    "wardrobe_wear_groups": "id user_id item_ids saved_look_id worn_at created_at",
    "user_events": "id user_id title event_type_id event_date event_time location notes created_at updated_at",
    "discovery_events": "id user_id event_type target_type target_id product_id surface position client_occurred_at received_at",
    "media_upload_authorizations": "user_id upload_id content_type size_bytes created_at expires_at status canonical_size_bytes canonical_width canonical_height completed_at",
    "tryon_jobs": "id user_id outfit_source garment_id garment_ids provider status consent_version consent_accepted_at retry_count retry_of_job_id completed_at created_at updated_at",
    "style_preparation_tasks": "id user_id goal_id title description lifecycle_state is_completed completed_at source linked_resource_id linked_resource_type linked_resource_revision sort_order version created_at updated_at",
    "style_challenges": "id user_id challenge_key challenge_revision title domain status explicitly_accepted goal_id linked_resource_id linked_resource_type linked_resource_revision activities_state progress_completed progress_total customer_confirmation_note accepted_at paused_at completed_at withdrawn_at version created_at updated_at",
    "style_real_world_actions": "id user_id action_type title goal_id challenge_id decision_id linked_resource_id linked_resource_type linked_resource_revision occurred_on date_precision approximate_period explicitly_confirmed source lifecycle_state correction_reason corrected_at withdrawn_at recorded_at version created_at updated_at",
    "style_outcome_records": "id user_id action_id outcome feedback_note purpose provenance lifecycle_state correction_reason corrected_at withdrawn_at recorded_at version created_at updated_at",
    "style_routines": "id user_id goal_id linked_resource_id linked_resource_type linked_resource_revision title description domain source explicitly_accepted lifecycle_state timezone current_schedule_revision schedule_revisions pause_periods started_on version created_at updated_at",
    "style_routine_check_ins": "id user_id routine_id scheduled_date schedule_revision status completed_at corrected_at correction_reason version created_at updated_at",
}
HISTORY_FIELDS = "id user_id attribute_key event_kind outcome reason_code previous_value candidate_value accepted_value evidence source_run_id profile_version_before profile_version_after recorded_at"


def export_statement(owner: UUID, *, history_enabled: bool = False):
    if not isinstance(owner, UUID):
        raise ValueError("Authenticated owner required")
    fields = dict(FIELDS)
    if history_enabled:
        fields["user_attribute_history"] = HISTORY_FIELDS
    projections = []
    for name, names in fields.items():
        table = Base.metadata.tables[name]
        args = [part for key in names.split() for part in (literal(key), table.c[key])]
        row = func.jsonb_build_object(*args)
        predicate = table.c.id == owner if name == "users" else table.c.user_id == owner
        if name == "discovery_events":
            predicate &= table.c.guest_session_id.is_(None)
        projections.append(
            select(func.coalesce(func.jsonb_agg(row), literal([], type_=JSONB)))
            .where(predicate).scalar_subquery().label(name)
        )
    return select(*projections)


def _safe_json(value):
    """Defense in depth for extensible historical JSON payloads.

    Media references are omitted recursively: old snapshots can contain signed
    URLs. Scope discloses this, rather than promising export of image binaries.
    """
    if isinstance(value, dict):
        return {
            key: _safe_json(item) for key, item in value.items()
            if not any(word in key.lower().replace("_", "") for word in (
                "token", "password", "secret", "authorization", "apikey",
                "signedurl", "mediaref", "imageurl", "photourl", "inputmedia",
            ))
        }
    if isinstance(value, list):
        return [_safe_json(item) for item in value]
    if isinstance(value, str) and ("X-Amz-" in value or "X-Goog-" in value or "sig=" in value):
        return "[temporary media access URL omitted]"
    return value


def export_personal_data(session, owner: UUID, *, history_enabled: bool = False) -> dict:
    records = dict(session.execute(export_statement(owner, history_enabled=history_enabled)).mappings().one())
    if not records["users"]:
        raise not_found()
    return {
        "schemaVersion": 1,
        "exportedAt": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "includedFamilies": list(records),
            "embeddedFamilies": {"user_state.preferences": [
                "my_plans (including executions and outcomes)", "structured_goals",
                "style_dna_details", "lifestyle", "explicit_style_preferences",
                "recommendation_exclusions", "privacy_controls",
                "settings", "behavioral_learning",
            ]},
            "excluded": {
                "credentials_and_internal_operations": "Authentication secrets, session records, leases and internal retry keys are not customer export data.",
                "media": "Image binaries, storage keys and temporary access URLs are not included; owned upload and try-on metadata is included.",
                "historical_json": "Credential-like fields and temporary media access URLs are redacted recursively.",
                "external_processors_and_backups": "Not accessible through the authoritative application record store.",
                **({} if history_enabled else {"user_attribute_history": "Attribute-history authorization gate is disabled; current provenance remains in user_state."}),
            },
        },
        "records": _safe_json(records),
    }
