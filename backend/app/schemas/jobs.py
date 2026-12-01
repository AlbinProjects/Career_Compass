from __future__ import annotations
from pydantic import BaseModel, Field, ConfigDict, field_validator

class JobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=3, max_length=180)
    department: str | None = Field(default=None, max_length=120)
    description: str = Field(min_length=30, max_length=12000)
    location: str = Field(min_length=2, max_length=180)
    workplace_type: str = Field(default="onsite", pattern="^(onsite|hybrid|remote)$")
    employment_type: str = Field(default="full_time", pattern="^(full_time|part_time|contract|internship|temporary)$")
    experience_min_years: float = Field(default=0, ge=0, le=60)
    experience_max_years: float | None = Field(default=None, ge=0, le=60)
    qualification: str | None = Field(default=None, max_length=180)
    required_skills: list[str] = Field(default_factory=list, max_length=80)
    preferred_skills: list[str] = Field(default_factory=list, max_length=80)
    salary_min: int | None = Field(default=None, ge=0, le=100000000)
    salary_max: int | None = Field(default=None, ge=0, le=100000000)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    openings: int = Field(default=1, ge=1, le=10000)
    status: str = Field(default="published", pattern="^(draft|published)$")

    @field_validator("title", "location")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def clean_skills(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(" ".join(item.split()) for item in value if item.strip()))

class JobUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=3, max_length=180)
    department: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, min_length=30, max_length=12000)
    location: str | None = Field(default=None, min_length=2, max_length=180)
    workplace_type: str | None = Field(default=None, pattern="^(onsite|hybrid|remote)$")
    employment_type: str | None = Field(default=None, pattern="^(full_time|part_time|contract|internship|temporary)$")
    experience_min_years: float | None = Field(default=None, ge=0, le=60)
    experience_max_years: float | None = Field(default=None, ge=0, le=60)
    qualification: str | None = Field(default=None, max_length=180)
    required_skills: list[str] | None = Field(default=None, max_length=80)
    preferred_skills: list[str] | None = Field(default=None, max_length=80)
    salary_min: int | None = Field(default=None, ge=0, le=100000000)
    salary_max: int | None = Field(default=None, ge=0, le=100000000)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    openings: int | None = Field(default=None, ge=1, le=10000)
    status: str | None = Field(default=None, pattern="^(draft|published|closed)$")

class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cover_letter: str | None = Field(default=None, max_length=5000)

class ApplicationStatusUpdate(BaseModel):
    status: str = Field(pattern="^(reviewing|shortlisted|interview|rejected|hired)$")
    recruiter_note: str | None = Field(default=None, max_length=2000)
