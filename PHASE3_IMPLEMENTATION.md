# Phase 3 — AI Resume Analysis

## Implemented

- `POST /api/v1/resume/analyze` (authenticated student-only multipart endpoint)
- PDF text extraction with PyMuPDF
- DOCX text extraction with python-docx
- 5 MB file limit, PDF/DOCX extension restriction and low-text rejection
- Gemini structured JSON analysis using `google-genai`
- Optional target job description comparison
- React upload and result panel embedded in the existing Resume Builder
- Explicit consent before transmitting resume text to Google Gemini
- No resume file or analysis persistence in this phase
- Existing browser-based resume builder and keyword checker retained

## Required local configuration

1. Install updated dependencies: `cd backend && python -m pip install -r requirements.txt`.
2. Add `GEMINI_API_KEY` to `backend/.env`; keep it server-only.
3. Keep `GEMINI_MODEL=gemini-2.5-flash` or set a model enabled for your Google AI Studio API key.
4. Start FastAPI and the Vite frontend.
5. Sign in with a student account, open Resume Builder, upload a PDF/DOCX, optionally paste a job description, and check the AI-processing consent box.

## Verification

Run `cd backend && python -m pytest -q`.

A live Gemini request was not executed during packaging because no user's API key was supplied. The frontend production build also requires installing the Node dependencies in the user's local environment.
