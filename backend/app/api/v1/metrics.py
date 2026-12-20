import time
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    AgentRun,
    DomainObservation,
    Finding,
    ScanJob,
    Target,
)

router = APIRouter(tags=["observability"])
_START_TIME = time.monotonic()


@router.get("/metrics")
def prometheus_metrics(db: Annotated[Session, Depends(get_db)]) -> Response:
    """Expose lightweight Prometheus-format metrics without any sensitive payload data."""
    uptime = round(time.monotonic() - _START_TIME, 2)
    targets = db.scalar(select(func.count(Target.id))) or 0
    scans = db.scalar(select(func.count(ScanJob.id))) or 0
    findings = db.scalar(select(func.count(Finding.id))) or 0
    observations = db.scalar(select(func.count(DomainObservation.id))) or 0
    agent_runs = db.scalar(select(func.count(AgentRun.id))) or 0

    lines = [
        "# HELP cybersentinel_uptime_seconds Process uptime in seconds.",
        "# TYPE cybersentinel_uptime_seconds gauge",
        f"cybersentinel_uptime_seconds {uptime}",
        "# HELP cybersentinel_targets_total Registered targets.",
        "# TYPE cybersentinel_targets_total gauge",
        f"cybersentinel_targets_total {targets}",
        "# HELP cybersentinel_scan_jobs_total Scan jobs recorded.",
        "# TYPE cybersentinel_scan_jobs_total gauge",
        f"cybersentinel_scan_jobs_total {scans}",
        "# HELP cybersentinel_findings_total Normalized findings stored.",
        "# TYPE cybersentinel_findings_total gauge",
        f"cybersentinel_findings_total {findings}",
        "# HELP cybersentinel_domain_observations_total Passive domain observations.",
        "# TYPE cybersentinel_domain_observations_total gauge",
        f"cybersentinel_domain_observations_total {observations}",
        "# HELP cybersentinel_agent_runs_total Bounded LangGraph agent runs.",
        "# TYPE cybersentinel_agent_runs_total gauge",
        f"cybersentinel_agent_runs_total {agent_runs}",
        "",
    ]
    return Response(
        content="\n".join(lines),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
