# CareerCompass — Phase 10: workflow regression testing

Phase 10 adds a repeatable backend integration-test layer for the main student/recruiter job workflow. Tests run through the actual FastAPI application and HTTP routes while mocking the Supabase service boundary. This validates routing, request schemas, authentication dependency wiring, role checks, company verification checks, ownership checks, and the data passed to persistence operations without requiring production credentials or changing live data.

## Covered workflows

- A verified company recruiter creates a published job; the API attaches the authenticated company and creator IDs.
- An unverified company cannot publish a job.
- A student can apply to a published job and the application is associated with the authenticated student.
- A student cannot apply when the job is no longer published/available.
- A verified recruiter can update an application for a job owned by that recruiter's company.
- A recruiter cannot update an application belonging to another company's job.

## Run the tests

From the `backend` directory:

```bash
python -m pytest -q
```

The integration tests use mocked Supabase responses. They are not a substitute for a staging test against a real Supabase project. Before production, configure a separate staging project, apply every migration in order, create student/company/admin test accounts, and manually verify signup/email confirmation, login/session refresh/logout, RLS isolation, private resume upload/download, Gemini calls, and the React-to-FastAPI deployment origin configuration.

## Deployment gate

Do not treat a passing local test suite as production certification. Complete the staging checklist in `DEPLOYMENT_CHECKLIST.md`, run the frontend lint and production build, and verify the hosted frontend and API over HTTPS before launch.
