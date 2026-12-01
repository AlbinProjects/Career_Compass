from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field, ConfigDict

class AssessmentSnapshotIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    career_scores: dict[str, float] = Field(default_factory=dict)
    course_scores: dict[str, float] = Field(default_factory=dict)
    advanced_career_traits: dict[str, Any] = Field(default_factory=dict)
    advanced_course_traits: dict[str, Any] = Field(default_factory=dict)
    career_results: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    course_results: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    academic_grades: dict[str, float] = Field(default_factory=dict)
    hobbies: list[str] = Field(default_factory=list, max_length=50)
    subjects: list[str] = Field(default_factory=list, max_length=50)

class StudentEvidence(BaseModel):
    qualification: str | None = Field(default=None, max_length=120)
    academic_percentage: float | None = Field(default=None, ge=0, le=100)
    entrance_exam: str | None = Field(default=None, max_length=120)
    entrance_score: float | None = Field(default=None, ge=0, le=100)
    subjects: list[str] = Field(default_factory=list, max_length=50)
    skills: list[str] = Field(default_factory=list, max_length=100)
    experience_years: float | None = Field(default=None, ge=0, le=60)

class CourseCriteria(BaseModel):
    model_config = ConfigDict(extra="forbid")
    course_name: str = Field(min_length=2, max_length=180)
    minimum_academic_percentage: float | None = Field(default=None, ge=0, le=100)
    accepted_qualifications: list[str] = Field(default_factory=list, max_length=30)
    entrance_exam: str | None = Field(default=None, max_length=120)
    minimum_entrance_score: float | None = Field(default=None, ge=0, le=100)
    required_subjects: list[str] = Field(default_factory=list, max_length=30)
    evidence: StudentEvidence

class JobCriteria(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_title: str = Field(min_length=2, max_length=180)
    required_skills: list[str] = Field(default_factory=list, max_length=100)
    required_qualification: str | None = Field(default=None, max_length=180)
    minimum_experience_years: float | None = Field(default=None, ge=0, le=60)
    preferred_skills: list[str] = Field(default_factory=list, max_length=100)
    evidence: StudentEvidence

class EligibilityResult(BaseModel):
    assessment: str
    target: str
    decision: str
    formal_checks: list[dict[str, Any]]
    suitability_score: int | None = None
    suitability_label: str
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    explanation: list[str]
    disclaimer: str
