"""Mocked end-to-end regression tests for the student/recruiter job workflow.

These exercise the real FastAPI routing, request validation, role checks and
service orchestration without requiring live Supabase credentials.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.auth import require_user
from app.main import app

STUDENT = {
    "id": "11111111-1111-4111-8111-111111111111",
    "email": "student@example.com",
    "_access_token": "test-student-token",
}
COMPANY_USER = {
    "id": "22222222-2222-4222-8222-222222222222",
    "email": "recruiter@example.com",
    "_access_token": "test-company-token",
}
JOB_ID = "33333333-3333-4333-8333-333333333333"
APPLICATION_ID = "44444444-4444-4444-8444-444444444444"
COMPANY_ID = "55555555-5555-4555-8555-555555555555"


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _set_user(user: dict[str, Any]) -> None:
    app.dependency_overrides[require_user] = lambda: user


def _job_payload(**overrides: Any) -> dict[str, Any]:
    return {
        "title": "Junior Python Developer",
        "description": "Build and maintain Python APIs, write automated tests, and collaborate with the product team.",
        "location": "Kozhikode, Kerala",
        "employment_type": "full_time",
        "required_skills": ["Python", "FastAPI"],
        "salary_min": 250000,
        "salary_max": 400000,
        **overrides,
    }


def test_verified_recruiter_can_create_published_job(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import jobs as jobs_api

    async def fake_select(table: str, query: str, token: str) -> list[dict[str, Any]]:
        if table == "profiles":
            return [{"id": COMPANY_USER["id"], "role": "company"}]
        if table == "company_members":
            return [{"company_id": COMPANY_ID, "member_role": "owner", "companies": {
                "id": COMPANY_ID, "name": "Example Tech", "verification_status": "verified"
            }}]
        return []

    async def fake_insert(table: str, payload: dict[str, Any], token: str) -> list[dict[str, Any]]:
        assert table == "jobs"
        assert payload["company_id"] == COMPANY_ID
        assert payload["created_by"] == COMPANY_USER["id"]
        return [{"id": JOB_ID, **payload}]

    monkeypatch.setattr(jobs_api, "rest_select", fake_select)
    monkeypatch.setattr(jobs_api, "rest_insert", fake_insert)
    _set_user(COMPANY_USER)

    response = client.post("/api/v1/jobs", json=_job_payload())

    assert response.status_code == 201
    assert response.json()["id"] == JOB_ID
    assert response.json()["status"] == "published"


def test_unverified_recruiter_cannot_publish_job(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import jobs as jobs_api

    async def fake_select(table: str, query: str, token: str) -> list[dict[str, Any]]:
        if table == "profiles":
            return [{"id": COMPANY_USER["id"], "role": "company"}]
        if table == "company_members":
            return [{"company_id": COMPANY_ID, "member_role": "owner", "companies": {
                "id": COMPANY_ID, "name": "Pending Tech", "verification_status": "pending"
            }}]
        return []

    monkeypatch.setattr(jobs_api, "rest_select", fake_select)
    _set_user(COMPANY_USER)

    response = client.post("/api/v1/jobs", json=_job_payload())

    assert response.status_code == 403
    assert "verified" in response.json()["detail"].lower()


def test_student_can_apply_to_published_job(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import jobs as jobs_api

    async def fake_select(table: str, query: str, token: str) -> list[dict[str, Any]]:
        if table == "profiles":
            return [{"id": STUDENT["id"], "role": "student"}]
        if table == "jobs":
            return [{"id": JOB_ID, "status": "published", "company_id": COMPANY_ID, "title": "Junior Python Developer"}]
        return []

    async def fake_insert(table: str, payload: dict[str, Any], token: str) -> list[dict[str, Any]]:
        assert table == "job_applications"
        assert payload["job_id"] == JOB_ID
        assert payload["applicant_id"] == STUDENT["id"]
        return [{"id": APPLICATION_ID, "status": "submitted", **payload}]

    monkeypatch.setattr(jobs_api, "rest_select", fake_select)
    monkeypatch.setattr(jobs_api, "rest_insert", fake_insert)
    _set_user(STUDENT)

    response = client.post(f"/api/v1/jobs/{JOB_ID}/apply", json={"cover_letter": "I am interested in this role."})

    assert response.status_code == 201
    assert response.json()["id"] == APPLICATION_ID
    assert response.json()["status"] == "submitted"


def test_student_cannot_apply_to_closed_or_missing_job(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import jobs as jobs_api

    async def fake_select(table: str, query: str, token: str) -> list[dict[str, Any]]:
        if table == "profiles":
            return [{"id": STUDENT["id"], "role": "student"}]
        return []  # No published job matched the API filter.

    monkeypatch.setattr(jobs_api, "rest_select", fake_select)
    _set_user(STUDENT)

    response = client.post(f"/api/v1/jobs/{JOB_ID}/apply", json={"cover_letter": "Please consider my application."})

    assert response.status_code == 404
    assert "no longer available" in response.json()["detail"].lower()


def test_recruiter_can_update_only_an_application_for_their_company(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import jobs as jobs_api
    patched: list[dict[str, Any]] = []

    async def fake_select(table: str, query: str, token: str) -> list[dict[str, Any]]:
        if table == "profiles":
            return [{"id": COMPANY_USER["id"], "role": "company"}]
        if table == "company_members":
            return [{"company_id": COMPANY_ID, "member_role": "owner", "companies": {
                "id": COMPANY_ID, "name": "Example Tech", "verification_status": "verified"
            }}]
        if table == "job_applications":
            return [{"id": APPLICATION_ID, "job_id": JOB_ID}]
        if table == "jobs":
            return [{"id": JOB_ID}]
        return []

    async def fake_patch(table: str, query: str, payload: dict[str, Any], token: str) -> None:
        patched.append({"table": table, "payload": payload})

    monkeypatch.setattr(jobs_api, "rest_select", fake_select)
    monkeypatch.setattr(jobs_api, "rest_patch", fake_patch)
    _set_user(COMPANY_USER)

    response = client.patch(
        f"/api/v1/company/applications/{APPLICATION_ID}",
        json={"status": "shortlisted", "recruiter_note": "Invite for a technical interview."},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Application status updated."
    assert patched == [{"table": "job_applications", "payload": {
        "status": "shortlisted", "recruiter_note": "Invite for a technical interview."
    }}]


def test_recruiter_cannot_update_application_from_another_company(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api import jobs as jobs_api

    async def fake_select(table: str, query: str, token: str) -> list[dict[str, Any]]:
        if table == "profiles":
            return [{"id": COMPANY_USER["id"], "role": "company"}]
        if table == "company_members":
            return [{"company_id": COMPANY_ID, "member_role": "owner", "companies": {
                "id": COMPANY_ID, "name": "Example Tech", "verification_status": "verified"
            }}]
        if table == "job_applications":
            return [{"id": APPLICATION_ID, "job_id": JOB_ID}]
        if table == "jobs":
            return []  # Job is not owned by the signed-in company.
        return []

    monkeypatch.setattr(jobs_api, "rest_select", fake_select)
    _set_user(COMPANY_USER)

    response = client.patch(
        f"/api/v1/company/applications/{APPLICATION_ID}",
        json={"status": "rejected"},
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
