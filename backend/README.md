# CareerCompass FastAPI backend

This service is introduced alongside the existing React frontend. Phase 1 provides configuration, CORS, service health and liveness endpoints. AI, auth and recruitment routes will be added in later phases.

## Local setup (Windows PowerShell)

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the development API docs and `http://127.0.0.1:8000/api/v1/health` for health status.

## Run tests

```powershell
python -m pytest -q
```

## Frontend

In the repository root, copy `.env.example` to `.env.local` and run `npm install` then `npm run dev`. The frontend defaults to `http://127.0.0.1:8000`. Set `VITE_API_BASE_URL` if the backend is hosted elsewhere.

## Secrets

Keep `GEMINI_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and all other private credentials in `backend/.env` or the deployment provider's secret manager. Never use a `VITE_` prefix for secrets.

## Supabase schema

Apply `../supabase/migrations/202612010001_initial_platform.sql` in the Supabase SQL Editor. The migration creates profiles, student profiles, companies and company membership foundations with RLS. Company ownership creation and role elevation are deliberately reserved for trusted server-side workflows.


## Phase 2 authentication configuration

Copy `.env.example` to `.env` and configure the Supabase URL, anon key and
server-only service-role key. Apply the two SQL migrations in the repository
`supabase/migrations` directory in numerical order. The FastAPI authentication
router exposes sign-up, sign-in, refresh, sign-out, current-user, profile update
and company onboarding endpoints under `/api/v1/auth`.

Session tokens are delivered only through HttpOnly cookies. Do not expose the
service-role key through frontend environment variables. Company role and
company ownership are created by the trusted `register_company_for_user` RPC.


Platform administration endpoints are protected by the `profiles.role = 'admin'`
check. The first admin must be provisioned manually by the project owner in the
Supabase SQL Editor; public sign-up cannot assign an admin role. Admin company
verification writes use the server-only service-role key.

## Phase 3 — AI resume analysis

Install the updated `requirements.txt` to add Google Gen AI, PyMuPDF,
python-docx and multipart form handling. Add `GEMINI_API_KEY` in the backend
`.env` file; keep it server-side. The authenticated endpoint is
`POST /api/v1/resume/analyze` and accepts PDF/DOCX uploads up to 5 MB, an
optional job description and explicit AI-processing consent. Only student
accounts can use it. Uploaded resumes are not persisted by this endpoint.
See the repository README for privacy and interpretation notes.


## Phase 7 — AI-assisted candidate matching

Apply `../supabase/migrations/202612010007_ai_candidate_matching.sql` after the Phase 6 job/application migration. This adds consent and private-resume metadata to `job_applications` and creates the private `job-application-resumes` Storage bucket. The bucket has no browser-facing object policies; FastAPI uses the server-only `SUPABASE_SERVICE_ROLE_KEY` for upload and download. Never expose that key in the frontend.

Students can optionally attach a PDF/DOCX resume (maximum 5 MB) when applying. Attaching a resume requires explicit consent to private storage and AI-assisted screening for that application. Existing cover-letter-only applications remain supported. Verified company recruiters can view the resume and request an AI comparison. The comparison combines Gemini resume extraction, local `sentence-transformers/all-MiniLM-L6-v2` semantic similarity, and transparent skill-coverage calculations. It is an assistive report only; recruiters must review original evidence and make independent decisions.

New routes:

- `POST /api/v1/jobs/{job_id}/apply-with-resume` — multipart application with resume and consent.
- `POST /api/v1/company/applications/{application_id}/analyse` — consent-gated recruiter comparison.
- `GET /api/v1/applications/{application_id}/resume` — private resume download for the applicant or verified owning company.

Install `requirements.txt` after pulling updates. The first matching request downloads the embedding model if it is not already cached. Configure Gemini and Supabase server credentials in `backend/.env`.

## Phase 9 — production API hardening

API responses now include defensive security headers and a response `X-Request-ID` for support and log correlation. Production mode additionally enables HSTS and disables interactive API docs. Review `../PHASE9_IMPLEMENTATION.md` before deploying; in particular, set exact HTTPS CORS origins and keep all private Supabase/Gemini credentials in the backend secret store.
