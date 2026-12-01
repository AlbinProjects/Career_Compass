# CareerCompass — Phase 2 implementation

## Included

- Supabase Auth sign-up, email/password sign-in, refresh and sign-out endpoints in FastAPI.
- HttpOnly access/refresh cookies; Supabase tokens are not exposed to React or browser storage.
- Shared React auth context and account panel.
- Student profile editing (name, education level, institution and graduation year).
- Company onboarding with company owner membership and `pending` verification status.
- Server-only company onboarding RPC using the Supabase service-role key.
- Role-aware landing experiences: student application, employer workspace and administrator verification workspace.
- Admin-only company verification queue with approve/reject actions.
- Role protection: public sign-up accepts only `student` or `company` intent; the actual company role is assigned only by the trusted onboarding RPC. Admin must be provisioned by the project owner in the Supabase SQL Editor.
- Phase 2 Supabase migration and setup documentation.

## Supabase setup required

1. Create a Supabase project.
2. Run `supabase/migrations/202612010001_initial_platform.sql`.
3. Run `supabase/migrations/202612010002_auth_company_onboarding.sql`.
4. Copy `backend/.env.example` to `backend/.env` and configure `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY`.
5. Keep `APP_ENV=development` locally. Production must use HTTPS and `APP_ENV=production`. Use `localhost` for both local frontend and API hosts so Lax cookies are same-site.
6. Set Supabase Auth Site URL / Redirect URLs for the frontend.
7. Create and confirm your own user, then assign the first admin role in the SQL Editor using the SQL shown in `README.md`.

## API endpoints

- `POST /api/v1/auth/signup`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`
- `PATCH /api/v1/auth/me`
- `POST /api/v1/auth/company-onboarding`
- `GET /api/v1/admin/companies?verification_status=pending`
- `PATCH /api/v1/admin/companies/{company_id}/verification`

## Validation performed

- `pytest -q backend/tests`: 9 passed.
- Python bytecode compilation: passed.
- TypeScript parser JSX syntax validation of the modified React files: passed.
- Full Vite production build: not run successfully in this environment because Vite dependencies were not installed; npm registry access timed out and the offline npm cache did not contain all packages. Run `npm ci` and `npm run build` on the development PC.

## Not yet connected

Supabase credentials have not been provided and migrations have not been executed against a live project. Live sign-up, email confirmation, company registration, admin verification and cookie behavior therefore still need to be tested against the user's Supabase project.
