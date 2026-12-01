# CareerCompass Phase 6 — Company Job Portal

## Delivered

- Student job discovery with title, location and employment-type filters.
- Job detail and application submission with optional cover letter.
- Student application history and status tracking.
- Company job creation, editing, draft/publish/close status and deletion.
- Company applicant inbox with recruiter status updates.
- Company verification gate: pending companies may save drafts, but only verified companies can publish vacancies or access applicant details.
- Structured job fields (skills, qualification, experience, employment type, work mode, salary, openings) retained for the Phase 7 matching engine.
- Supabase Row Level Security for job listings, applications, verified company details and applicant identity visibility.

## Database setup

Apply `supabase/migrations/202612010006_jobs_and_applications.sql` in Supabase SQL Editor after the earlier project migrations. The migration creates `jobs` and `job_applications`, indexes, timestamp triggers and access policies.

## API routes

| Method | Route | Access |
|---|---|---|
| GET | `/api/v1/jobs` | Signed-in student |
| POST | `/api/v1/jobs` | Company member; publishing requires verified company |
| GET | `/api/v1/jobs/mine` | Company member |
| PATCH | `/api/v1/jobs/{job_id}` | Owning company member |
| DELETE | `/api/v1/jobs/{job_id}` | Owning company member |
| POST | `/api/v1/jobs/{job_id}/apply` | Signed-in student |
| GET | `/api/v1/applications/mine` | Signed-in student |
| GET | `/api/v1/company/applications` | Verified company member |
| PATCH | `/api/v1/company/applications/{application_id}` | Verified owning company member |

## Run

Backend: activate the backend virtual environment, install `backend/requirements.txt`, then run `uvicorn app.main:app --reload --port 8000`.

Frontend: run `npm ci` then `npm run dev` from the project root.

The frontend and backend use the existing Phase 2 Supabase Auth cookies. Do not expose the Supabase service-role key in frontend environment variables.

## Verification performed

- Python compilation passed.
- Backend test suite: 39 passed.
- FastAPI OpenAPI schema generation passed and all nine new routes were present.
- ZIP integrity checked after packaging.
- Vite production build was not verified: `npm ci` timed out and `vite` was unavailable in this execution environment. Run `npm ci && npm run build` locally.

## Scope notes

This phase implements vacancy publishing and application workflow. It does not yet implement AI candidate ranking, resume attachment storage, interview scheduling, recruiter invitations or email notifications; those are subsequent features. The current application form accepts an optional cover letter only.
