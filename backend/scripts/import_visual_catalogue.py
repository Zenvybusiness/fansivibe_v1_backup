"""Controlled CLI runner for importing approved validation visual assets.

Usage:
    python backend/scripts/import_visual_catalogue.py --dry-run
    python backend/scripts/import_visual_catalogue.py
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict
import json
from pathlib import Path
import sys

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.application.visual_catalogue_import import VisualCatalogueImporter
from app.config.settings import get_settings
from app.infrastructure.db.session import SessionLocal
from app.infrastructure.db.visual_catalogue_sql import VisualCatalogueSQLRepository
from app.infrastructure.external.production_visual_asset_storage import (
    ProductionVisualAssetStorage,
)
from app.infrastructure.external.storage import get_default_storage_adapter


async def _main(dry_run: bool) -> int:
    settings = get_settings()
    storage_adapter = get_default_storage_adapter(settings)
    visual_storage = ProductionVisualAssetStorage(storage_adapter)

    with SessionLocal() as db:
        repo = VisualCatalogueSQLRepository(db)
        importer = VisualCatalogueImporter(repository=repo, storage=visual_storage)
        report = await importer.run(dry_run=dry_run)

    print(json.dumps(asdict(report), indent=2))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import approved visual catalogue assets.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate records without uploading to object storage or writing to the database.",
    )
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_main(dry_run=args.dry_run)))
