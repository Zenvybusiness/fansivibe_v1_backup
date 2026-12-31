"""AFC-11A — Supported continuous PostgreSQL-backed worker runner (no Redis/Celery).

Usage (authorized environment only; do NOT run against fansivibe_catalogue_dev without approval):
    DATABASE_URL=postgresql+psycopg://... AMAZON_ASSOCIATE_TAG=fansivibestor-21 \\
    AMAZON_MOBILE_APP_APPROVED=false backend/.venv/bin/python backend/scripts/afc_worker.py
"""

from __future__ import annotations

import os
import signal
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.application.orchestration_service import run_worker_loop  # noqa: E402


def main() -> None:
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise SystemExit("DATABASE_URL is required.")
    stop_event = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop_event.set())
    engine = create_engine(db_url, future=True)
    session_local = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        processed = run_worker_loop(
            session_local,
            worker_id=os.environ.get("AFC_WORKER_ID", f"afc-worker-{os.getpid()}"),
            stop_event=stop_event,
        )
        print(f"AFC_WORKER_STOPPED processed={processed}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
