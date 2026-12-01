from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_assessment_snapshot_requires_login():
    assert client.get("/api/v1/assessments/snapshot").status_code == 401
    assert client.put("/api/v1/assessments/snapshot", json={"career_scores": {"analytical": 80}}).status_code == 401


def test_course_eligibility_requires_login():
    payload = {
        "course_name": "MSc Data Science",
        "minimum_academic_percentage": 60,
        "accepted_qualifications": ["BTech"],
        "evidence": {"qualification": "BTech", "academic_percentage": 75},
    }
    assert client.post("/api/v1/eligibility/course/evaluate", json=payload).status_code == 401


def test_job_eligibility_requires_login():
    payload = {
        "job_title": "Python Developer",
        "required_skills": ["Python"],
        "evidence": {"skills": ["Python"]},
    }
    assert client.post("/api/v1/eligibility/job/evaluate", json=payload).status_code == 401
