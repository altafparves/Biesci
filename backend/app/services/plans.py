"""Single source of truth for subscription plans and entitlement checks.

Limits use None for "unlimited". Plan data is served to the frontend via GET /api/v1/plans.
"""

from datetime import datetime, timezone
from typing import Any, Optional
from fastapi import HTTPException, status
from sqlmodel import Session, func, select
from app.infrastructure.db.models import SourceFileModel, UserModel, WorkspaceModel

PLAN_ORDER = ("free", "cram", "ace")
DEFAULT_PLAN = "free"

PLANS: dict[str, dict[str, Any]] = {
    "free": {
        "name": "Free",
        "priceIdr": 0,
        "price": "Rp0",
        "period": None,
        "tagline": "Try it on one course.",
        "popular": False,
        "limits": {
            "workspaces": 2,
            "filesPerWorkspace": 5,
            "topicMapYears": 1,
            "lecturerDossier": False,
            "examPredictionsPerWorkspace": 0,
            "practiceSetsPerMonth": 3,
            "zipExport": False,
            "priorityProcessing": False,
        },
    },
    "cram": {
        "name": "Cram",
        "priceIdr": 29000,
        "price": "Rp29k",
        "period": "/ month",
        "tagline": "For the weeks before exams.",
        "popular": True,
        "limits": {
            "workspaces": 6,
            "filesPerWorkspace": 30,
            "topicMapYears": None,
            "lecturerDossier": True,
            "examPredictionsPerWorkspace": 1,
            "practiceSetsPerMonth": 30,
            "zipExport": True,
            "priorityProcessing": False,
        },
    },
    "ace": {
        "name": "Ace",
        "priceIdr": 59000,
        "price": "Rp59k",
        "period": "/ month",
        "tagline": "For every course, all semester.",
        "popular": False,
        "limits": {
            "workspaces": None,
            "filesPerWorkspace": None,
            "topicMapYears": None,
            "lecturerDossier": True,
            "examPredictionsPerWorkspace": None,
            "practiceSetsPerMonth": None,
            "zipExport": True,
            "priorityProcessing": True,
        },
    },
}


def _count_label(n: Optional[int]) -> str:
    return "Unlimited" if n is None else str(n)


def _display_features(limits: dict[str, Any]) -> dict[str, Any]:
    """Human-readable table rows: true = included, None = locked, text = the limit."""
    years = limits["topicMapYears"]
    predictions = limits["examPredictionsPerWorkspace"]
    practice = limits["practiceSetsPerMonth"]
    return {
        "Workspaces": _count_label(limits["workspaces"]),
        "Files per workspace": _count_label(limits["filesPerWorkspace"]),
        "OCR + AI tagging": True,
        "Topic Map": "Cross-year" if years is None else f"{years} year",
        "Lecturer Dossier": True if limits["lecturerDossier"] else None,
        "Exam Prediction": (
            "Unlimited" if predictions is None else (None if predictions == 0 else f"{predictions} per workspace")
        ),
        "Practice Sets": "Unlimited" if practice is None else f"{practice} / month",
        "ZIP export": True if limits["zipExport"] else None,
        "Priority processing": True if limits["priorityProcessing"] else None,
    }


def plans_payload() -> list[dict[str, Any]]:
    return [
        {"id": pid, **PLANS[pid], "features": _display_features(PLANS[pid]["limits"])}
        for pid in PLAN_ORDER
    ]


def normalize_plan(plan: Optional[str]) -> str:
    return plan if plan in PLANS else DEFAULT_PLAN


def limits_for(user: UserModel) -> dict[str, Any]:
    return PLANS[normalize_plan(user.plan)]["limits"]


def _plan_name(user: UserModel) -> str:
    return PLANS[normalize_plan(user.plan)]["name"]


def upgrade_required(feature: str, required_plan: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        detail={
            "code": "upgrade_required",
            "feature": feature,
            "requiredPlan": required_plan,
            "message": message,
        },
    )


def _next_plan(user: UserModel) -> str:
    idx = PLAN_ORDER.index(normalize_plan(user.plan))
    return PLAN_ORDER[min(idx + 1, len(PLAN_ORDER) - 1)]


def check_workspace_create(session: Session, user: UserModel) -> None:
    limit = limits_for(user)["workspaces"]
    if limit is None:
        return
    owned = session.exec(
        select(func.count()).select_from(WorkspaceModel).where(WorkspaceModel.user_id == user.id)
    ).one()
    if owned >= limit:
        raise upgrade_required(
            "workspaces",
            _next_plan(user),
            f"Your {_plan_name(user)} plan allows {limit} workspaces. Upgrade to add more.",
        )


def check_source_upload(session: Session, user: UserModel, workspace_id: str, incoming: int) -> None:
    limit = limits_for(user)["filesPerWorkspace"]
    if limit is None:
        return
    existing = session.exec(
        select(func.count()).select_from(SourceFileModel).where(SourceFileModel.workspace_id == workspace_id)
    ).one()
    if existing + incoming > limit:
        raise upgrade_required(
            "filesPerWorkspace",
            _next_plan(user),
            f"Your {_plan_name(user)} plan allows {limit} files per workspace. Upgrade to upload more.",
        )


def require_lecturer_dossier(user: UserModel) -> None:
    if not limits_for(user)["lecturerDossier"]:
        raise upgrade_required("lecturerDossier", "cram", "Lecturer Dossier is available on Cram and Ace.")


def require_zip_export(user: UserModel) -> None:
    if not limits_for(user)["zipExport"]:
        raise upgrade_required("zipExport", "cram", "ZIP export is available on Cram and Ace.")


def require_prediction_access(user: UserModel) -> None:
    if limits_for(user)["examPredictionsPerWorkspace"] == 0:
        raise upgrade_required("examPrediction", "cram", "Exam Prediction is available on Cram and Ace.")


def check_prediction_generate(user: UserModel, workspace: WorkspaceModel) -> None:
    require_prediction_access(user)
    limit = limits_for(user)["examPredictionsPerWorkspace"]
    if limit is not None and workspace.prediction_runs >= limit:
        raise upgrade_required(
            "examPrediction",
            "ace",
            f"Your {_plan_name(user)} plan allows {limit} Exam Prediction per workspace. Upgrade to Ace for unlimited.",
        )


def current_month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def practice_used_this_month(user: UserModel) -> int:
    return user.practice_used if user.practice_month == current_month() else 0


def check_practice_generate(user: UserModel) -> None:
    limit = limits_for(user)["practiceSetsPerMonth"]
    if limit is not None and practice_used_this_month(user) >= limit:
        raise upgrade_required(
            "practiceSets",
            _next_plan(user),
            f"You have used all {limit} practice sets for this month. Upgrade for more.",
        )


def record_practice_generated(session: Session, user: UserModel) -> None:
    """Monthly counter resets lazily: a new calendar month (UTC) starts again at 1."""
    month = current_month()
    user.practice_used = (user.practice_used + 1) if user.practice_month == month else 1
    user.practice_month = month
    session.add(user)
    session.commit()


def record_prediction_generated(session: Session, workspace: WorkspaceModel) -> None:
    workspace.prediction_runs += 1
    session.add(workspace)
    session.commit()
