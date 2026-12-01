# CareerCompass staging and production checklist

## Container deployment

- [ ] Build backend and frontend images from the committed Dockerfiles.
- [ ] Run `docker compose config` and verify no secrets are printed or committed.
- [ ] Confirm frontend Nginx proxies `/api/` to the backend and SPA routes fall back to `index.html`.
- [ ] Confirm `/api/v1/health/ready` returns 503 with missing required Supabase settings and 200 after configuration.
- [ ] Terminate TLS at the hosting ingress/reverse proxy; do not expose the backend container directly.

## Configuration and secrets

- [ ] Create separate Supabase projects for development/staging and production.
- [ ] Configure backend `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` in the hosting provider's secret manager.
- [ ] Configure `GEMINI_API_KEY` server-side only; never put it in a `VITE_` variable.
- [ ] Set `APP_ENV=production` and the exact HTTPS frontend origin in `CORS_ORIGINS`.
- [ ] Confirm `COOKIE_SAMESITE` and HTTPS cookie behavior for the chosen frontend/API domain arrangement.
- [ ] Set `VITE_API_BASE_URL` to the deployed API base URL.

## Database and storage

- [ ] Apply all SQL migrations in `supabase/migrations` in numerical order.
- [ ] Confirm RLS is enabled on all user/tenant data tables and test with non-admin accounts.
- [ ] Confirm the `job-application-resumes` bucket is private and has no public read policy.
- [ ] Verify storage cleanup when a job with resume-bearing applications is deleted.
- [ ] Provision the first platform admin through a trusted manual process; never via public signup.

## Workflow smoke tests

- [ ] Student signup, email confirmation, login, refresh, and logout.
- [ ] Student profile update and assessment snapshot save/load.
- [ ] Resume analysis with consent; reject missing consent and unsupported/oversized files.
- [ ] RAG upload, retrieval, and chatbot response; confirm user-level document isolation.
- [ ] Company onboarding and pending-verification state.
- [ ] Admin company verification; verify pending company cannot publish jobs before approval.
- [ ] Verified recruiter creates, edits, publishes, and closes a job.
- [ ] Student browses jobs, applies, and views application status.
- [ ] Private resume is accessible to its student owner and verified owning recruiter only; test an unrelated account is denied.
- [ ] Recruiter AI candidate comparison returns evidence-based analysis and does not auto-change application status.
- [ ] Admin overview contains aggregate counts only and remains admin-only.

## Release checks

- [ ] `python -m pytest -q` passes in a clean backend environment.
- [ ] `npm ci` completes from the lockfile, then `npm run lint` and `npm run build` pass.
- [ ] API liveness and readiness endpoints report expected state without exposing secrets.
- [ ] API docs are disabled in production and HSTS is present only over HTTPS production traffic.
- [ ] Check browser console, API logs, CORS preflight, cookie flags, and request IDs.
- [ ] Configure backups, monitoring, error alerting, and a rollback plan.
