"""Apply a deliberate owner review of recent skin/body observations."""

from datetime import datetime, timezone
from uuid import UUID

from app.api.errors import conflict, not_found, validation
from app.application.hair_beard_review import REVIEW_MAX_AGE, _timestamp
from app.domain.hair_beard_observations import SOURCE
from app.domain.ports.repositories import AnalysisRunRepository, UserStateRepository
from app.domain.skin_body_observations import CONTRACT_VERSION, REVIEW_FIELDS


def apply_skin_body_review(
    *, runs: AnalysisRunRepository, user_state: UserStateRepository, user_id: UUID,
    run_id: UUID, selections: dict[str, str | None], expected_version: int,
):
    run = runs.get_for_user(user_id=user_id, run_id=run_id)
    if run is None:
        raise not_found()
    result = run.result or {}
    subject_assoc = result.get("subjectAssociation")
    appearance_err = result.get("appearance_error")
    if (
        (isinstance(subject_assoc, dict) and subject_assoc.get("status") == "ambiguous_subject")
        or (isinstance(appearance_err, dict) and appearance_err.get("reason") == "ambiguous_subject")
    ):
        raise validation([{"field": "skinBodyReview.runId", "error": "Ambiguous subject observations are not eligible for review"}])
    observations = result.get("skinBodyObservations")
    kind = result.get("analysisKind")
    if (
        run.status != "completed"
        or run.run_type not in {"outfit", "hairstyle"}
        or not isinstance(observations, dict)
        or (kind is not None and kind != "bodyAppearance")
    ):
        raise validation([{"field": "skinBodyReview.runId", "error": "No eligible image observations"}])
    dispositions = result.get("observationDispositions")
    if not isinstance(dispositions, dict):
        dispositions = {}

    values = {}
    evidence = {}
    now = datetime.now(timezone.utc)
    for field, replacement in selections.items():
        error = {"field": f"skinBodyReview.selections.{field}", "error": "Invalid or missing observation"}
        if field not in REVIEW_FIELDS:
            raise validation([error])
        key, choices = REVIEW_FIELDS[field]

        def valid(value: object) -> bool:
            return isinstance(value, str) and value in choices

        item = observations.get(field)
        field_disposition = dispositions.get(field)
        if field_disposition is not None and field_disposition != "eligible_for_user_review":
            raise validation([error])
        if (
            not isinstance(item, dict)
            or not valid(item.get("value"))
            or item.get("source_run_id") != str(run_id)
            or item.get("source") != SOURCE
            or item.get("algorithm_version") != CONTRACT_VERSION
            or item.get("status") != "estimated"
            or not isinstance(item.get("model_version"), str)
            or not item["model_version"].strip()
            or (replacement is not None and not valid(replacement))
        ):
            raise validation([error])
        analyzed = _timestamp(item.get("analysis_timestamp"))
        captured = _timestamp(item.get("capture_timestamp"))
        if analyzed is None or (item.get("capture_timestamp") is not None and captured is None):
            raise validation([error])
        if analyzed > now or not now - REVIEW_MAX_AGE <= (captured or analyzed) <= analyzed:
            raise conflict("stale_observation")

        observed = item["value"]
        values[key] = observed if replacement is None else replacement
        if values[key] == observed:
            evidence[key] = {
                "value": observed,
                "source": SOURCE,
                "source_run_id": str(run_id),
                "status": "estimated",
                "model_version": item["model_version"],
                "algorithm_version": CONTRACT_VERSION,
                "analysis_timestamp": analyzed.isoformat(),
                "capture_timestamp": captured.isoformat() if captured else None,
                "observed_at": (captured or analyzed).isoformat(),
                "evidence_quality": "unknown",
                "limitations": ["Image estimate. Visibility and classification accuracy are unverified."],
                "confidence": None,
                "confirmed_by_user": False,
                "accepted_at": now.isoformat(),
            }

    if not user_state.update_profile(
        user_id=user_id, current_appearance=values, expected_version=expected_version,
        accepted_evidence=evidence, review_confirmed_beard_clear=False,
    ):
        raise not_found()
    record = user_state.get_profile(user_id=user_id)
    if record is None:
        raise not_found()
    return record
