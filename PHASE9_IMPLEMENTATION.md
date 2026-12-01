# CareerCompass Phase 9 — Production readiness and API hardening

## Implemented

- Added API security headers: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and a restrictive API `Content-Security-Policy`.
- Added `Cache-Control: no-store` to API responses to reduce the risk of browser/proxy caching of account and application data.
- Added request correlation IDs. A safe incoming `X-Request-ID` is preserved; malformed values are replaced with a generated UUID. The ID is returned in the response header.
- Added HSTS only when `APP_ENV=production`; local development is not forced to HTTPS.
- Added middleware tests for headers, request-ID validation, and production HSTS behavior.

## Production environment checklist

1. Set `APP_ENV=production` on the API host. This disables FastAPI's interactive docs and enables HSTS and secure auth cookies.
2. Set `CORS_ORIGINS` to the exact HTTPS frontend origin(s), comma-separated. Do not use `*` when cookie credentials are enabled.
3. Set `COOKIE_SAMESITE=none` only when frontend and API are cross-site and both are served over HTTPS. Keep `lax` for same-site deployments.
4. Configure `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` on the backend host only. Never expose the service-role key through a `VITE_` variable.
5. Configure `GEMINI_API_KEY` on the backend host only. Keep `VITE_API_BASE_URL` limited to the public API base URL.
6. Apply all SQL migrations in `supabase/migrations/` to the intended Supabase project before enabling the related feature flows.
7. Use a persistent production database and private Supabase Storage bucket policies from the supplied migrations. Verify tenant and user ownership policies with separate student, company, and admin accounts.
8. Configure HTTPS, platform backups, monitoring, and a deployment rollback strategy at the hosting/provider layer.

## Validation

From `backend/`:

```bash
pytest -q
python -m compileall -q app
```

From the project root:

```bash
npm ci
npm run lint
npm run build
```

The automated backend tests validate the application code with mocked or isolated dependencies. They do not prove that the deployed Supabase policies, Gemini credentials, storage bucket, or production domains are configured correctly. Complete the production checklist against a staging deployment before public launch.

## Scope note

This phase does not claim a live production deployment, external penetration test, or end-to-end verification against a real Supabase/Gemini project. Those require the owner's staging credentials and hosting environment.
