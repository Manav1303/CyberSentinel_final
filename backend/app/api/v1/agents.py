from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.providers import LLMProviderError
from app.database.session import get_db
from app.models.entities import AgentRun, AgentRunStatus
from app.schemas.agents import AgentRunRead
from app.services.agent_service import AgentWorkflowError, investigate_finding

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/investigate/{finding_id}", response_model=AgentRunRead)
def run_investigation(
    finding_id: str, db: Annotated[Session, Depends(get_db)]
) -> AgentRun:
    try:
        return investigate_finding(db, finding_id=finding_id)
    except AgentWorkflowError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except LLMProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.get("/runs", response_model=list[AgentRunRead])
def list_agent_runs(
    db: Annotated[Session, Depends(get_db)],
    finding_id: str | None = None,
    run_status: AgentRunStatus | None = None,
) -> list[AgentRun]:
    stmt = select(AgentRun).order_by(AgentRun.created_at.desc())
    if finding_id:
        stmt = stmt.where(AgentRun.finding_id == finding_id)
    if run_status:
        stmt = stmt.where(AgentRun.status == run_status)
    return list(db.scalars(stmt).all())


@router.get("/runs/{run_id}", response_model=AgentRunRead)
def get_agent_run(run_id: str, db: Annotated[Session, Depends(get_db)]) -> AgentRun:
    run = db.get(AgentRun, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent run not found."
        )
    return run
