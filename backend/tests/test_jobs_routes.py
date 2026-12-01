from app.main import app

def test_job_routes_are_registered():
    paths = {route.path for route in app.routes}
    expected = {
        "/api/v1/jobs", "/api/v1/jobs/mine", "/api/v1/jobs/{job_id}",
        "/api/v1/jobs/{job_id}/apply", "/api/v1/applications/mine",
        "/api/v1/company/applications", "/api/v1/company/applications/{application_id}",
        "/api/v1/jobs/{job_id}/apply-with-resume",
        "/api/v1/company/applications/{application_id}/analyse",
        "/api/v1/applications/{application_id}/resume",
    }
    assert expected.issubset(paths)
