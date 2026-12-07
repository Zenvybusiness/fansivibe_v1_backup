"""Execute the internal hairstyle pilot on a local User Model fixture."""

import argparse
import json
from pathlib import Path

from app.application.hairstyle_pilot import (
    INTERPRETATIONS, SHORT_CROP_INTERPRETATIONS, RequestContext, evaluate_hairstyles,
)
from app.data.ffo import corpus
from app.data.ffo.visual_references import LocalVisualReferences
from app.domain.value_objects import HairstylePreferences
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fixture", type=Path)
    mode.add_argument("--catalog", action="store_true", help="Inspect the 15 short-haircut and crop entries")
    parser.add_argument("--short-crops", action="store_true", help="Include supported K7.V8.1 interpretations")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    if (args.root is None) != (args.manifest is None):
        parser.error("--root and --manifest must be supplied together")
    try:
        if args.manifest is not None:
            index = corpus.build_index(corpus.load_documents())
            visuals = LocalVisualReferences.load(args.manifest, index, args.root)
        else:
            visuals = None
        if args.catalog:
            catalog = []
            for profile in CatalogKnowledgeSource().retrieve_internal_hairstyle_profiles():
                canonical = profile["canonical_id"]
                if canonical != "hair-french-crop" and profile.get("catalog_batch") != "short-crops-v81":
                    continue
                if profile.get("catalog_classification") == "supporting_family":
                    continue
                catalog.append({
                    **profile,
                    "catalog_classification": profile.get("catalog_classification", "independent"),
                    "decision_supported": canonical in (INTERPRETATIONS | SHORT_CROP_INTERPRETATIONS),
                    "visual_references": [
                        item.model_dump(mode="json") for item in visuals.list_internal(canonical)
                    ] if visuals else [],
                    "source_candidates": [
                        item.model_dump(mode="json") for item in visuals.list_source_candidates(canonical)
                    ] if visuals else [],
                    "customer_eligible": False, "training_eligible": False,
                })
            print(json.dumps(catalog, indent=2))
            return
        fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
        context = fixture.get("request_context", {})
        looks = fixture.get("look_preferences", {})
        result = evaluate_hairstyles(
            fixture["style_profile"], fixture["preferences"],
            observations=fixture.get("hairBeardObservations"),
            look_preferences=HairstylePreferences(
                excludedLookIds=frozenset(looks.get("excludedLookIds", ())),
                preferredLookIds=frozenset(looks.get("preferredLookIds", ())),
            ),
            request=RequestContext(
                checks=tuple(context.get("checks", {}).items()),
                preferred_features=tuple(context.get("preferred_features", ())),
                excluded_features=tuple(context.get("excluded_features", ())),
                boundaries=tuple(context.get("boundaries", ())),
            ),
            visuals=visuals,
            include_short_crops=args.short_crops,
        )
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Hairstyle pilot inspection failed: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
