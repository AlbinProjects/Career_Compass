from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_admin_overview_requires_authenticated_admin():
    response = client.get("/api/v1/admin/overview")
    assert response.status_code == 401
    assert "sign in" in response.json()["detail"].lower()
