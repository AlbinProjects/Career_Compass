"""Authenticated resume analysis endpoints."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.auth import require_user
from app.schemas.resume import ResumeAnalysis
from app.services.gemini_resume import analyse_with_gemini
from app.services.resume_parser import extract_resume_text
from app.services.supabase_auth import rest_select

router = APIRouter(prefix="/resume", tags=["AI resume analysis"])


@router.post("/analyze", response_model=ResumeAnalysis)
async def analyse_resume(
    file: UploadFile = File(...),
    job_description: str | None = Form(default=None, max_length=20_000),
    consent_to_ai_processing: bool = Form(...),
    user: dict[str, Any] = Depends(require_user),
) -> ResumeAnalysis:
    """Analyse a PDF/DOCX resume for the signed-in student; file contents are not persisted."""
    if not consent_to_ai_processing:
        raise HTTPException(status_code=400, detail="Consent is required before sending a resume to Gemini for analysis.")

    profiles = await rest_select("profiles", "select=role&id=eq." + user["id"], user["_access_token"])
    if not profiles or profiles[0].get("role") != "student":
        raise HTTPException(status_code=403, detail="Resume analysis is available to student accounts only.")

    _, resume_text = await extract_resume_text(file)
    description = job_description.strip() if job_description and job_description.strip() else None
    return await analyse_with_gemini(resume_text, description)
