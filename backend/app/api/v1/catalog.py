from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.test_catalog import MVP_ATTACK_FAMILIES, build_test_plan

router = APIRouter(prefix="/catalog", tags=["catalog"])


class TestPlanRequest(BaseModel):
    target_id: str
    has_test_accounts: bool = False
    is_sandbox: bool = False


@router.get("/tests")
def list_attack_families() -> list[dict[str, object]]:
    return [
        {
            "id": spec.id,
            "name": spec.name,
            "tier": spec.tier,
            "tier_label": spec.tier_label,
            "cwe_id": spec.cwe_id,
            "scanner_adapter": spec.scanner_adapter,
            "required_test_type": spec.required_test_type,
            "auto_eligible": spec.auto_eligible,
            "requires_test_accounts": spec.requires_test_accounts,
            "requires_sandbox": spec.requires_sandbox,
            "description": spec.description,
        }
        for spec in MVP_ATTACK_FAMILIES
    ]


@router.post("/plan")
def create_test_plan(
    payload: TestPlanRequest, db: Annotated[Session, Depends(get_db)]
) -> dict[str, object]:
    try:
        return build_test_plan(
            db,
            target_id=payload.target_id,
            has_test_accounts=payload.has_test_accounts,
            is_sandbox=payload.is_sandbox,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
