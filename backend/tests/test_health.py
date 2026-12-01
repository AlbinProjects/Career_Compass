from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "CareerCompass API is running"
    assert response.json()["health"] == "/api/v1/health"


def test_health_endpoint_reports_integrations_without_secrets() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["api_version"] == "v1"
    assert set(body["integrations"]) == {"supabase_configured", "gemini_configured"}
    serialized = response.text.lower()
    assert "gemini_api_key" not in serialized
    assert "supabase_service_role_key" not in serialized


def test_liveness_endpoint() -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_auth_endpoints_fail_closed_when_supabase_is_not_configured() -> None:
    from app.core.config import settings
    original_url, original_key = settings.supabase_url, settings.supabase_anon_key
    try:
        settings.supabase_url = ""
        settings.supabase_anon_key = ""
        response = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "not-a-real-password"})
        assert response.status_code == 503
        assert "not configured" in response.json()["detail"].lower()
    finally:
        settings.supabase_url, settings.supabase_anon_key = original_url, original_key


def test_auth_me_requires_a_session_cookie() -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_signup_rejects_short_password_before_network_call() -> None:
    response = client.post("/api/v1/auth/signup", json={
        "email": "student@example.com", "password": "short",
        "full_name": "Test Student", "account_type": "student"
    })
    assert response.status_code == 422


def test_company_role_cannot_be_requested_as_a_signup_role() -> None:
    response = client.post("/api/v1/auth/signup", json={
        "email": "student@example.com", "password": "long-enough-password",
        "full_name": "Test Student", "account_type": "admin"
    })
    assert response.status_code == 422


def test_company_onboarding_requires_authentication() -> None:
    response = client.post("/api/v1/auth/company-onboarding", json={"name": "Example Company"})
    assert response.status_code == 401


def test_admin_routes_require_authenticated_user() -> None:
    assert client.get("/api/v1/admin/companies").status_code == 401
    assert client.patch(
        "/api/v1/admin/companies/00000000-0000-0000-0000-000000000001/verification",
        json={"verification_status": "verified"},
    ).status_code == 401


def test_api_responses_include_security_and_request_id_headers() -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "health-check-42"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "health-check-42"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"


def test_readiness_fails_when_required_supabase_configuration_is_missing() -> None:
    from app.core.config import settings
    original = (settings.supabase_url, settings.supabase_anon_key, settings.supabase_service_role_key)
    try:
        settings.supabase_url = "https://example.supabase.co"
        settings.supabase_anon_key = "anon-test"
        settings.supabase_service_role_key = ""
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 503
        body = response.json()["detail"]
        assert body["status"] == "not_ready"
        assert body["missing_required_configuration"] == ["supabase_service_role_key"]
        assert "service_role_key" not in response.text or "supabase_service_role_key" in response.text
        assert "anon-test" not in response.text
    finally:
        settings.supabase_url, settings.supabase_anon_key, settings.supabase_service_role_key = original


def test_readiness_passes_when_required_configuration_is_present() -> None:
    from app.core.config import settings
    original = (settings.supabase_url, settings.supabase_anon_key, settings.supabase_service_role_key)
    try:
        settings.supabase_url = "https://example.supabase.co"
        settings.supabase_anon_key = "anon-test"
        settings.supabase_service_role_key = "service-role-test"
        response = client.get("/api/v1/health/ready")
        assert response.status_code == 200
        assert response.json()["status"] == "ready"
        assert response.json()["integrations"]["supabase_configured"] is True
        assert "service-role-test" not in response.text
    finally:
        settings.supabase_url, settings.supabase_anon_key, settings.supabase_service_role_key = original
