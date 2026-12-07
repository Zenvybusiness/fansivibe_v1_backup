"""Offline inspection of a private visual manifest against the bundled FFO corpus."""

import argparse
import json
from pathlib import Path

from app.data.ffo import corpus
from app.data.ffo.visual_references import LocalVisualReferences


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Private local media root")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--canonical", required=True)
    args = parser.parse_args()
    try:
        index = corpus.build_index(corpus.load_documents())
        registry = LocalVisualReferences.load(args.manifest, index, args.root)
        term = index["by_canonical"].get(("term", args.canonical))
        if term is None:
            parser.error(f"unknown canonical concept: {args.canonical}")
        references = [
            {
                **record.model_dump(mode="json"),
                "local_file_integrity": "verified",
                "customer_eligible": registry.customer_eligible(record.set_id),
                "training_eligible": registry.training_eligible(record.set_id),
            }
            for record in registry.list_internal(args.canonical)
        ]
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Visual manifest inspection failed: {exc}\n")
    print(json.dumps({
        "canonical_id": args.canonical,
        "canonical_status": term["status"],
        "reference_sets": references,
        "source_candidates": [
            candidate.model_dump(mode="json") for candidate in registry.list_source_candidates(args.canonical)
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
