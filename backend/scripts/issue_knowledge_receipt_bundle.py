"""Attest existing FFO decision receipts using an external trust config.

The trust config must be kept outside the repository and protected with the
host's secret-file access controls. This command does not create keys or
approval decisions, and refuses test-only trust anchors.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data.ffo import corpus
from app.data.ffo.approval_receipt_authoring import attest_approval_bundle
from app.data.ffo.approval_receipts import TrustAnchor

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def _external_json(path: Path, label: str) -> dict:
    resolved = path.resolve(strict=True)
    if resolved.is_relative_to(REPOSITORY_ROOT):
        raise ValueError(f"{label}_must_be_outside_repository")
    value = json.loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{label}_must_be_object")
    return value


def _load_production_anchor(path: Path) -> TrustAnchor:
    config = _external_json(path, "trust_config")
    if config.get("test_only") is not False:
        raise ValueError("production_trust_config_required")
    if not isinstance(config.get("authority_id"), str) or not config["authority_id"].strip():
        raise ValueError("invalid_trust_authority")

    def identities(key: str) -> frozenset[str]:
        values = config.get(key)
        if not isinstance(values, list) or any(not isinstance(item, str) or not item.strip() for item in values):
            raise ValueError(f"invalid_trust_{key}")
        return frozenset(values)

    try:
        secret = base64.b64decode(config["hmac_secret_base64"], validate=True)
    except (KeyError, ValueError) as exc:
        raise ValueError("invalid_external_signing_material") from exc
    return TrustAnchor(
        authority_id=config["authority_id"],
        trusted_reviewers=identities("trusted_reviewers"),
        trusted_usage_approvers=identities("trusted_usage_approvers"),
        trusted_release_authorizers=identities("trusted_release_authorizers"),
        trusted_withdrawers=identities("trusted_withdrawers"),
        hmac_secret=secret,
        require_hmac=True,
        allowed_events=identities("allowed_events"),
        test_only=False,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decisions", type=Path, required=True, help="existing-format receipt decisions JSON, without attestation")
    parser.add_argument("--trust-config", type=Path, required=True, help="externally protected production trust config")
    parser.add_argument("--output", type=Path, required=True, help="new output file; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        decisions = _external_json(args.decisions, "decision_file")
        anchor = _load_production_anchor(args.trust_config)
        bundle = attest_approval_bundle(
            decisions, documents=corpus.load_documents(), trust_anchor=anchor
        )
        output = args.output.resolve()
        if output.is_relative_to(REPOSITORY_ROOT):
            raise ValueError("output_must_be_outside_repository")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(output, flags, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(bundle, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print(f"verified bundle written: {output} ({len(bundle['receipts'])} receipts)")
        return 0
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        print(f"receipt bundle not issued: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
