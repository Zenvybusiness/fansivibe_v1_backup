"""Inspect internal FFO grooming knowledge from the local catalog."""

import argparse
from dataclasses import asdict
import json

from app.domain.ports.external import KnowledgeError
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--catalog", action="store_true")
    mode.add_argument("--profile", metavar="CANONICAL_ID")
    mode.add_argument("--general", action="store_true")
    mode.add_argument("--operations", action="store_true")
    parser.add_argument("--objective")
    parser.add_argument("--region")
    args = parser.parse_args()
    if not args.general and (args.objective is not None or args.region is not None):
        parser.error("--objective and --region require --general")

    source = CatalogKnowledgeSource()
    try:
        if args.catalog:
            result = [
                {key: profile.get(key) for key in (
                    "canonical_id", "name", "family", "revision", "status",
                    "complete", "customer_eligible", "issues",
                )}
                for profile in source.retrieve_internal_grooming_profiles()
            ]
        elif args.profile:
            result = source.lookup_internal_grooming_profile(args.profile)
            if result is None:
                raise ValueError(f"unknown canonical grooming profile {args.profile!r}")
        elif args.general:
            result = source.retrieve_internal_general_grooming(objective=args.objective, region=args.region)
        else:
            result = []
            for look in source.retrieve_grooming_looks():
                inspection = source.inspect_grooming_look_association(look.id)
                result.append({**inspection, "look": asdict(look)})
    except (KnowledgeError, ValueError) as exc:
        parser.exit(1, f"Grooming inspection failed: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
