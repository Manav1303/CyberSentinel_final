"""Celery + Redis worker scaffold for scheduled authorized assessments (Phase 6).

Actual Celery broker execution requires `celery[redis]` installed and a running worker process.
Every queued scan task MUST re-validate authorization immediately before execution via
`execute_scan_job`.
"""

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.services.scan_service import execute_scan_job


def get_broker_config() -> dict[str, str]:
    settings = get_settings()
    return {
        "broker_url": settings.redis_url,
        "result_backend": settings.redis_url,
    }


def run_scheduled_scan_job(scan_job_id: str) -> str:
    """Worker entrypoint that re-checks authorization at execution time."""
    db = SessionLocal()
    try:
        job = execute_scan_job(db, scan_job_id=scan_job_id, actor="celery-worker")
        return job.status.value
    finally:
        db.close()
