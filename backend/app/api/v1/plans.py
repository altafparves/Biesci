from typing import Any
from fastapi import APIRouter
from app.services.plans import plans_payload

router = APIRouter(prefix="/plans", tags=["plans"])


@router.get(
    "",
    summary="List subscription plans and limits",
)
def list_plans() -> list[dict[str, Any]]:
    """Public: return the single `PLANS` config (display rows in `features`, machine limits in `limits`)."""
    return plans_payload()
