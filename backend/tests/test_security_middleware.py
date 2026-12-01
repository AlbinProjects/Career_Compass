from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.middleware import SecurityHeadersMiddleware


def make_client(production: bool = False) -> TestClient:
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware, production=production)

    @app.get("/api/ping")
    def ping():
        return {"status": "ok"}

    return TestClient(app)


def test_security_headers_are_added_to_api_responses():
    response = make_client().get("/api/ping")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_valid_request_id_is_preserved_for_traceability():
    response = make_client().get("/api/ping", headers={"X-Request-ID": "trace-123_test"})
    assert response.headers["x-request-id"] == "trace-123_test"


def test_unsafe_request_id_is_replaced():
    response = make_client().get("/api/ping", headers={"X-Request-ID": "bad value\r\nInjected: yes"})
    request_id = response.headers["x-request-id"]
    assert request_id != "bad value\r\nInjected: yes"
    assert 1 <= len(request_id) <= 64


def test_hsts_is_only_added_in_production_mode():
    development = make_client().get("/api/ping")
    production = make_client(production=True).get("/api/ping")
    assert "strict-transport-security" not in development.headers
    assert production.headers["strict-transport-security"].startswith("max-age=31536000")
