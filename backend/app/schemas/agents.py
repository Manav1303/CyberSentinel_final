from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.entities import AgentRunStatus


class AgentRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    workflow_name: str
    finding_id: str | None
    target_id: str | None
    provider: str
    model: str
    status: AgentRunStatus
    observed_evidence: dict[str, object]
    analysis_output: dict[str, object]
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None
