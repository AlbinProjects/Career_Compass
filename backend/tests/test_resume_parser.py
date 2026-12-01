from io import BytesIO

import fitz
import pytest
from docx import Document
from fastapi import HTTPException, UploadFile

from app.services.resume_parser import extract_resume_bytes, extract_resume_text


@pytest.mark.asyncio
async def test_extracts_text_from_docx() -> None:
    document = Document()
    document.add_paragraph("Alex Student")
    document.add_paragraph("Python developer with experience building REST APIs and data dashboards.")
    stream = BytesIO()
    document.save(stream)
    upload = UploadFile(filename="candidate.docx", file=BytesIO(stream.getvalue()))
    filename, text = await extract_resume_text(upload)
    assert filename == "candidate.docx"
    assert "Python developer" in text


@pytest.mark.asyncio
async def test_extracts_text_from_pdf() -> None:
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Alex Student - Python developer with practical experience in APIs and analytics.")
    content = pdf.tobytes()
    pdf.close()
    upload = UploadFile(filename="candidate.pdf", file=BytesIO(content))
    _, text = await extract_resume_text(upload)
    assert "Python developer" in text


@pytest.mark.asyncio
async def test_rejects_unsupported_extension() -> None:
    upload = UploadFile(filename="candidate.txt", file=BytesIO(b"some resume text"))
    with pytest.raises(HTTPException) as error:
        await extract_resume_text(upload)
    assert error.value.status_code == 415


@pytest.mark.asyncio
async def test_rejects_empty_file() -> None:
    upload = UploadFile(filename="candidate.pdf", file=BytesIO(b""))
    with pytest.raises(HTTPException) as error:
        await extract_resume_text(upload)
    assert error.value.status_code == 400


@pytest.mark.asyncio
async def test_rejects_unreadable_or_image_only_pdf() -> None:
    pdf = fitz.open()
    pdf.new_page()
    content = pdf.tobytes()
    pdf.close()
    upload = UploadFile(filename="scanned.pdf", file=BytesIO(content))
    with pytest.raises(HTTPException) as error:
        await extract_resume_text(upload)
    assert error.value.status_code == 422


def test_resume_analysis_requires_authentication() -> None:
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.post(
        "/api/v1/resume/analyze",
        files={"file": ("candidate.pdf", b"fake pdf", "application/pdf")},
        data={"consent_to_ai_processing": "true"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_gemini_service_fails_clearly_when_key_is_missing() -> None:
    from app.core.config import settings
    from app.services.gemini_resume import analyse_with_gemini

    original = settings.gemini_api_key
    try:
        settings.gemini_api_key = ""
        with pytest.raises(HTTPException) as error:
            await analyse_with_gemini("A sufficiently long resume text for a test candidate.", None)
        assert error.value.status_code == 503
        assert "GEMINI_API_KEY" in error.value.detail
    finally:
        settings.gemini_api_key = original


def test_resume_prompt_treats_uploaded_content_as_untrusted_and_no_jd_as_no_score() -> None:
    from app.services.gemini_resume import _analysis_prompt

    prompt = _analysis_prompt("Python developer resume text", None)
    assert "untrusted data" in prompt
    assert "Do not calculate a job-match score" in prompt
    assert "Python developer resume text" in prompt


@pytest.mark.asyncio
async def test_extracts_text_from_resume_bytes():
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Candidate profile with Python, FastAPI, PostgreSQL and practical software development experience.")
    content = pdf.tobytes()
    pdf.close()
    filename, text = await extract_resume_bytes("resume.pdf", content)
    assert filename == "resume.pdf"
    assert "FastAPI" in text
