"""Student assessment persistence and transparent course/job eligibility checks."""
from __future__ import annotations
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from app.api.auth import require_user
from app.schemas.eligibility import AssessmentSnapshotIn, CourseCriteria, JobCriteria
from app.services.eligibility_engine import evaluate_course, evaluate_job
from app.services.supabase_auth import rest_select, rest_upsert

router = APIRouter(prefix="", tags=["Assessment and eligibility"])

async def _require_student(user: dict[str, Any]) -> None:
    rows = await rest_select("profiles", "select=role&id=eq." + user["id"], user["_access_token"])
    if not rows or rows[0].get("role") != "student":
        raise HTTPException(status_code=403, detail="This feature is available to student accounts only.")

@router.put("/assessments/snapshot")
async def save_assessment_snapshot(payload: AssessmentSnapshotIn, user: dict[str, Any] = Depends(require_user)) -> dict[str, str]:
    await _require_student(user)
    data = payload.model_dump(mode="json")
    await rest_upsert("assessment_snapshots", {"user_id": user["id"], "assessment_data": data}, user["_access_token"], on_conflict="user_id")
    return {"message": "Your assessment snapshot was saved securely."}

@router.get("/assessments/snapshot")
async def get_assessment_snapshot(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    await _require_student(user)
    rows = await rest_select("assessment_snapshots", "select=assessment_data,updated_at&user_id=eq." + user["id"] + "&limit=1", user["_access_token"])
    if not rows:
        return {"assessment_data": None, "updated_at": None}
    return rows[0]

async def _get_snapshot(user: dict[str, Any]) -> dict[str, Any]:
    rows = await rest_select("assessment_snapshots", "select=assessment_data&user_id=eq." + user["id"] + "&limit=1", user["_access_token"])
    if not rows or not rows[0].get("assessment_data"):
        raise HTTPException(status_code=409, detail="Complete an assessment and save your results before running eligibility checks.")
    return rows[0]["assessment_data"]

@router.post("/eligibility/course/evaluate")
async def course_eligibility(payload: CourseCriteria, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    await _require_student(user)
    snapshot = await _get_snapshot(user)
    return evaluate_course(payload.model_dump(mode="json"), snapshot)

@router.post("/eligibility/job/evaluate")
async def job_eligibility(payload: JobCriteria, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    await _require_student(user)
    snapshot = await _get_snapshot(user)
    return evaluate_job(payload.model_dump(mode="json"), snapshot)
