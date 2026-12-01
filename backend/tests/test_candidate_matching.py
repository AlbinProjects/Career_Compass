from types import SimpleNamespace

from app.services.candidate_matching import build_candidate_match_report


def test_candidate_report_scores_skill_coverage_and_semantic_similarity():
    analysis = SimpleNamespace(
        extracted_skills=["Python", "FastAPI", "PostgreSQL"],
        resume_summary="Backend developer building Python APIs.",
        experience_highlights=["Built API services"],
        education_summary=["BTech"],
        highest_qualification="BTech Computer Science",
        total_experience_years=2.5,
        improvement_suggestions=["Add deployment metrics"],
        limitations=[],
    )
    job = {"required_skills": ["Python", "FastAPI", "Docker"], "preferred_skills": ["PostgreSQL", "AWS"], "qualification": "BTech", "experience_min_years": 2}
    report = build_candidate_match_report(analysis, job, 0.8)
    assert report["matched_required_skills"] == ["Python", "FastAPI"]
    assert report["missing_required_skills"] == ["Docker"]
    assert report["matched_preferred_skills"] == ["PostgreSQL"]
    assert report["components"]["semantic_similarity"]["score"] == 80
    assert report["human_review_required"] is True
    assert report["match_score"] == 69
    assert report["components"]["qualification_evidence"]["status"] == "evidence_found"
    assert report["components"]["experience_evidence"]["status"] == "at_least_listed_minimum"


def test_candidate_report_handles_missing_structured_job_skills():
    analysis = SimpleNamespace(extracted_skills=[], resume_summary="", experience_highlights=[], education_summary=[], highest_qualification=None, total_experience_years=None, improvement_suggestions=[], limitations=[])
    report = build_candidate_match_report(analysis, {}, 0.5)
    assert report["match_score"] == 50
    assert report["matched_required_skills"] == []
