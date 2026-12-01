from app.services.eligibility_engine import evaluate_course, evaluate_job


def test_course_meets_supplied_criteria_and_scores_suitability_separately():
    criteria = {
        "course_name": "MSc Data Science",
        "minimum_academic_percentage": 60,
        "accepted_qualifications": ["BTech", "BSc"],
        "entrance_exam": "CUET-PG",
        "minimum_entrance_score": 65,
        "required_subjects": ["Mathematics"],
        "evidence": {"qualification": "BTech ECE", "academic_percentage": 72,
                     "entrance_exam": "CUET-PG", "entrance_score": 70,
                     "subjects": ["Mathematics", "Physics"], "skills": [],
                     "experience_years": None},
    }
    result = evaluate_course(criteria, {"course_scores": {"analytical": 80, "numerical": 70}})
    assert result["decision"] == "meets_all_listed_criteria"
    assert result["suitability_score"] == 75
    assert all(item["status"] == "met" for item in result["formal_checks"])


def test_course_missing_information_is_not_automatically_failed():
    criteria = {
        "course_name": "MSc Statistics", "minimum_academic_percentage": 60,
        "accepted_qualifications": [], "entrance_exam": None,
        "minimum_entrance_score": None, "required_subjects": [],
        "evidence": {"qualification": None, "academic_percentage": None,
                     "entrance_exam": None, "entrance_score": None,
                     "subjects": [], "skills": [], "experience_years": None},
    }
    result = evaluate_course(criteria, {})
    assert result["decision"] == "needs_more_information"
    assert result["formal_checks"][0]["status"] == "not_provided"
    assert result["suitability_score"] is None


def test_job_reports_required_skill_gaps_and_transparent_score():
    criteria = {
        "job_title": "Python Developer", "required_skills": ["Python", "SQL", "FastAPI"],
        "preferred_skills": ["Docker"], "required_qualification": "BTech",
        "minimum_experience_years": 1,
        "evidence": {"qualification": "BTech ECE", "academic_percentage": None,
                     "entrance_exam": None, "entrance_score": None,
                     "subjects": [], "skills": ["Python", "SQL"], "experience_years": 2},
    }
    result = evaluate_job(criteria, {})
    assert result["matched_skills"] == ["Python", "SQL"]
    assert result["missing_skills"] == ["FastAPI"]
    assert result["decision"] == "does_not_meet_all_listed_requirements"
    assert result["suitability_score"] is not None


def test_empty_job_requirements_do_not_claim_eligibility():
    criteria = {
        "job_title": "Developer", "required_skills": [], "preferred_skills": [],
        "required_qualification": None, "minimum_experience_years": None,
        "evidence": {"qualification": None, "academic_percentage": None,
                     "entrance_exam": None, "entrance_score": None,
                     "subjects": [], "skills": [], "experience_years": None},
    }
    result = evaluate_job(criteria, {})
    assert result["decision"] == "requirements_not_supplied"
    assert result["suitability_score"] is None
