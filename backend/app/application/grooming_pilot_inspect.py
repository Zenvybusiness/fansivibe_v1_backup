"""Run the draft grooming evaluator on a local, read-only fixture."""

import argparse
import json
from pathlib import Path

from app.application.grooming_pilot import evaluate_grooming
from app.application.grooming_pilot_context import GroomingContext
from app.domain.ports.external import KnowledgeError


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--profile", action="append", help="Exact canonical ID; repeat to compare")
    parser.add_argument("--objective", action="append", help="General Grooming objective; repeat to compare")
    parser.add_argument("--region", help="Limit the specified objective(s) to one region")
    args = parser.parse_args()
    if args.region and not args.objective:
        parser.error("--region requires --objective")
    try:
        fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
        profiles = args.profile if args.profile is not None else fixture.get("profiles", ()) if not args.objective else ()
        general = ([(objective, args.region) for objective in args.objective] if args.objective else
                   fixture.get("general", ()) if not args.profile else ())
        result = evaluate_grooming(
            fixture.get("style_profile", {}), fixture.get("preferences", {}),
            observations=fixture.get("hairBeardObservations"),
            context=GroomingContext.model_validate(fixture.get("request_context", {})),
            profiles=tuple(profiles), general=tuple(tuple(item) for item in general),
        )
    except (OSError, ValueError, TypeError, KnowledgeError) as exc:
        parser.exit(1, f"Grooming evaluator inspection failed: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
