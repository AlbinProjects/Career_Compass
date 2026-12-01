# Phase 7 — AI Recruitment & Candidate Matching

## Included
- Optional PDF/DOCX resume attachment when a student applies to a job.
- Explicit, per-application consent for private resume storage and AI-assisted screening.
- Private Supabase Storage bucket; all file operations are performed server-side using the service-role key.
- Secure resume download limited to the applicant or the verified company owning the vacancy.
- Recruiter-triggered candidate comparison using Gemini for resume evidence extraction, Sentence Transformers for semantic similarity, and deterministic skill coverage.
- Company applicant view displays comparison score, component scores, matched skills, missing skills, summary, and human-review notice. Analysed applicants are ordered by comparison score; unanalysed applicants remain visible.
- Gemini extracts highest qualification and total experience only where the resume provides evidence. These appear as separate checks and are not included in the match score.
- Existing cover-letter-only applications and existing job workflows remain supported.

## New migration
Apply `supabase/migrations/202612010007_ai_candidate_matching.sql` after Phase 6. It adds consent, private file metadata, JSON report fields, timestamp tracking, and a private Storage bucket.

## New API routes
- `POST /api/v1/jobs/{job_id}/apply-with-resume`
- `POST /api/v1/company/applications/{application_id}/analyse`
- `GET /api/v1/applications/{application_id}/resume`

## Scoring method
- Required skill coverage: 60%
- Preferred skill coverage: 10%
- Semantic similarity: 30%
- If a job has no required/preferred skill lists, available component weights are normalised.

This is not a trained hiring classifier and does not predict job performance. It must not automatically reject or select applicants. Skill not found in a resume is not proof the candidate lacks that skill. Recruiters must review the source resume and assess candidates individually.

## Setup
1. Apply migration `202612010007_ai_candidate_matching.sql` in Supabase SQL Editor.
2. Ensure `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `GEMINI_API_KEY` are configured in `backend/.env`.
3. Install backend dependencies: `pip install -r requirements.txt`.
4. Restart FastAPI and the Vite frontend.
5. Students attach a resume and explicitly consent during application. Verified recruiters can open the applicant list and select **Analyse candidate**.
