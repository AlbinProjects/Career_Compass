import pytest
from pydantic import ValidationError
from app.schemas.jobs import JobCreate, JobUpdate, ApplicationCreate, ApplicationStatusUpdate

def valid_job(**overrides):
    payload = {
        "title": "Python API Developer",
        "description": "Build and maintain backend services and collaborate with the product team.",
        "location": "Kochi, Kerala",
        "required_skills": ["Python", " SQL ", "Python"],
    }
    payload.update(overrides)
    return payload

def test_job_create_normalizes_skills_and_defaults():
    job = JobCreate(**valid_job())
    assert job.required_skills == ["Python", "SQL"]
    assert job.status == "published"
    assert job.currency == "INR"

def test_job_create_rejects_short_description():
    with pytest.raises(ValidationError):
        JobCreate(**valid_job(description="Too short"))

def test_job_create_rejects_unknown_status():
    with pytest.raises(ValidationError):
        JobCreate(**valid_job(status="live"))

def test_job_update_allows_partial_changes():
    update = JobUpdate(status="closed")
    assert update.model_dump(exclude_unset=True) == {"status": "closed"}

def test_application_status_is_constrained():
    assert ApplicationStatusUpdate(status="shortlisted").status == "shortlisted"
    with pytest.raises(ValidationError):
        ApplicationStatusUpdate(status="approved")

def test_cover_letter_length_is_limited():
    with pytest.raises(ValidationError):
        ApplicationCreate(cover_letter="x" * 5001)
