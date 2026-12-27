"""Structured output returned by the AI resume analyser."""
from pydantic import BaseModel, Field


class JobMatch(BaseModel):
    match_score: int | None = Field(default=None, ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    relevant_experience: list[str] = Field(default_factory=list)
    explanation: str = ""


class ResumeAnalysis(BaseModel):
    resume_summary: str = ""
    extracted_skills: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)
    experience_highlights: list[str] = Field(default_factory=list)
    education_summary: list[str] = Field(default_factory=list)
    highest_qualification: str | None = None
    total_experience_years: float | None = Field(default=None, ge=0, le=60)
    job_match: JobMatch = Field(default_factory=JobMatch)
    limitations: list[str] = Field(default_factory=list)
