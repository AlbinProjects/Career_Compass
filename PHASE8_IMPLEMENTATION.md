# CareerCompass Phase 8 — Platform integration and dashboards

## What changed

- Added a student Career Hub that brings together the saved assessment snapshot, assessment-derived career/course directions, recent applications, and current published opportunities.
- Added an explicit action to save the latest in-session assessment snapshot to the authenticated student's account. The dashboard does not silently claim unsaved browser state is persisted.
- Added a platform-admin overview endpoint with aggregate counts for students, companies, verification queues, jobs, applications, and assessment snapshots. It returns counts only, not student records or personal data.
- Added aggregate recruitment funnel metrics to the existing company workspace.
- Kept the existing student assessment, resume, RAG, eligibility, job search, company recruitment, and admin company verification flows.

## New endpoint

`GET /api/v1/admin/overview`

Requires an authenticated account whose server-side `profiles.role` is `admin`. Uses the service-role key only on the backend to obtain exact aggregate counts. No service-role credential is sent to the browser.

## Student Career Hub data sources

- `GET /api/v1/assessments/snapshot`
- `GET /api/v1/applications/mine`
- `GET /api/v1/jobs?limit=8`
- `PUT /api/v1/assessments/snapshot` when the student explicitly chooses “Save latest results”.

The career/course lists shown are the existing assessment outputs. The dashboard does not claim they are AI predictions or guaranteed outcomes.

## Database changes

No new migration is required. The overview uses existing `profiles`, `companies`, `jobs`, `job_applications`, and `assessment_snapshots` tables created in earlier phases.

## Validation

Run backend tests with `pytest -q` from `backend/`, and frontend checks with `npm run build` and `npm run lint` from the project root.
