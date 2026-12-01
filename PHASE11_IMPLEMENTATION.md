# Phase 11 — Deployment packaging and readiness

## Delivered

- Added a backend Docker image for FastAPI/Uvicorn.
- Added a multi-stage frontend Docker image (Node build + Nginx static hosting).
- Added Nginx SPA fallback and same-origin `/api/` reverse proxy, preserving cookie-based auth behavior.
- Added `compose.yaml` to run the backend and frontend together. Supply real backend secrets in `backend/.env`; do not commit that file.
- Added `/api/v1/health/ready`, which returns HTTP 503 when required Supabase URL, anon key, or service-role key are missing. It reports only missing setting names, never values.
- Changed the frontend API base default to relative URLs; Vite development uses a proxy to `127.0.0.1:8000`.

## Important limitations

Readiness verifies configuration presence, not successful network connectivity, database migrations, storage policies, or Gemini model access. The liveness endpoint remains independent of third-party services. Gemini is reported as configured/ not configured but is not required for process readiness; AI features need a separate staging smoke test.

## Run with Docker Compose

1. Copy `backend/.env.example` to `backend/.env` and fill in the real Supabase and Gemini values.
2. Review `.env.example` and set the exact public frontend origin in `CORS_ORIGINS`.
3. Run `docker compose up --build`.
4. Open `http://localhost:8080`; check `http://localhost:8080/api/v1/health/ready`.
5. Before production, terminate TLS at a trusted reverse proxy/load balancer and set the public HTTPS origin. Do not expose the backend port publicly.

## Validation

- Backend unit/API tests cover both readiness success and missing-configuration failure.
- Container builds and live provider connectivity must be verified in the deployment environment; they are not claimed as passed by source-level tests.
