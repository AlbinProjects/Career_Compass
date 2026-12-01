"""Transparent criteria checks and assessment-based suitability scoring.

This is deliberately a rules/matching engine, not a trained ML classifier.
It never treats missing evidence as a failure or claims official eligibility
without the criteria and student evidence required for the check.
"""
from __future__ import annotations
import re
from typing import Any


def _norm(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).strip()


def _same(left: str | None, right: str | None) -> bool:
    a, b = _norm(left), _norm(right)
    return bool(a and b and (a == b or a in b or b in a))


def _mean_score(scores: dict[str, Any]) -> int | None:
    values = [float(v) for v in scores.values() if isinstance(v, (int, float)) and 0 <= float(v) <= 100]
    return round(sum(values) / len(values)) if values else None


def _label(score: int | None) -> str:
    if score is None: return "Not enough assessment data"
    if score >= 80: return "Strong suitability"
    if score >= 65: return "Good suitability"
    if score >= 50: return "Developing suitability"
    return "Lower current alignment"


def evaluate_course(criteria: dict[str, Any], snapshot: dict[str, Any]) -> dict[str, Any]:
    e = criteria["evidence"]
    checks: list[dict[str, Any]] = []
    explanations: list[str] = []
    def add(name: str, status: str, detail: str): checks.append({"criterion": name, "status": status, "detail": detail})

    minimum = criteria.get("minimum_academic_percentage")
    if minimum is not None:
        actual = e.get("academic_percentage")
        add("Academic percentage", "not_provided" if actual is None else ("met" if actual >= minimum else "not_met"),
            f"Required {minimum:g}%; " + ("student percentage not provided" if actual is None else f"student has {actual:g}%"))

    accepted = criteria.get("accepted_qualifications") or []
    if accepted:
        actual = e.get("qualification")
        ok = any(_same(actual, item) for item in accepted)
        add("Qualification", "not_provided" if not actual else ("met" if ok else "not_met"),
            "Accepted: " + ", ".join(accepted) + ("; student qualification not provided" if not actual else f"; student has {actual}"))

    exam = criteria.get("entrance_exam")
    min_exam = criteria.get("minimum_entrance_score")
    if exam:
        actual_exam, actual_score = e.get("entrance_exam"), e.get("entrance_score")
        if not actual_exam or actual_score is None:
            add("Entrance exam", "not_provided", f"Requires {exam}" + (f" with at least {min_exam:g}" if min_exam is not None else ""))
        elif not _same(actual_exam, exam):
            add("Entrance exam", "not_met", f"Required {exam}; supplied {actual_exam}")
        elif min_exam is not None:
            add("Entrance exam score", "met" if actual_score >= min_exam else "not_met", f"Required {min_exam:g}; supplied {actual_score:g}")
        else:
            add("Entrance exam", "met", f"Exam supplied: {actual_exam}")

    required_subjects = criteria.get("required_subjects") or []
    if required_subjects:
        subjects = e.get("subjects") or snapshot.get("subjects") or []
        missing = [s for s in required_subjects if not any(_same(s, x) for x in subjects)]
        add("Required subjects", "not_provided" if not subjects else ("not_met" if missing else "met"),
            "Required: " + ", ".join(required_subjects) + ("; student subjects not provided" if not subjects else ("; missing: " + ", ".join(missing) if missing else "; all listed subjects supplied")))

    statuses = [c["status"] for c in checks]
    if "not_met" in statuses:
        decision = "does_not_meet_listed_criteria"
        explanations.append("At least one supplied mandatory criterion is not met. Review the failed checks and verify the institution's current official rules.")
    elif "not_provided" in statuses:
        decision = "needs_more_information"
        explanations.append("No failure has been inferred from missing information. Add the missing evidence to complete the listed checks.")
    else:
        decision = "meets_all_listed_criteria" if checks else "criteria_not_supplied"
        explanations.append("All supplied checks are met." if checks else "No formal admission criteria were supplied, so formal eligibility cannot be determined.")

    score = _mean_score(snapshot.get("course_scores") or {})
    if score is not None:
        explanations.append("Suitability is based on the average of the saved course-assessment scores; it is separate from formal admission eligibility.")
    return {"assessment": "course", "target": criteria["course_name"], "decision": decision, "formal_checks": checks,
            "suitability_score": score, "suitability_label": _label(score), "matched_skills": [], "missing_skills": [],
            "explanation": explanations, "disclaimer": "This checks only the criteria entered here. It is not an admission decision. Confirm current requirements with the official institution or exam authority."}


def evaluate_job(criteria: dict[str, Any], snapshot: dict[str, Any]) -> dict[str, Any]:
    e = criteria["evidence"]
    required = criteria.get("required_skills") or []
    preferred = criteria.get("preferred_skills") or []
    skills = e.get("skills") or []
    matched = [s for s in required if any(_same(s, x) for x in skills)]
    missing = [s for s in required if s not in matched]
    preferred_matched = [s for s in preferred if any(_same(s, x) for x in skills)]
    checks: list[dict[str, Any]] = []
    if required:
        checks.append({"criterion": "Required skills", "status": "met" if not missing else "not_met", "detail": f"Matched {len(matched)} of {len(required)} listed required skills."})
    qualification = criteria.get("required_qualification")
    if qualification:
        actual = e.get("qualification")
        checks.append({"criterion": "Qualification", "status": "not_provided" if not actual else ("met" if _same(actual, qualification) else "not_met"), "detail": f"Required {qualification}; supplied {actual or 'not provided'}"})
    minimum_exp = criteria.get("minimum_experience_years")
    if minimum_exp is not None:
        actual_exp = e.get("experience_years")
        checks.append({"criterion": "Experience", "status": "not_provided" if actual_exp is None else ("met" if actual_exp >= minimum_exp else "not_met"), "detail": f"Required {minimum_exp:g} years; supplied {actual_exp if actual_exp is not None else 'not provided'}"})

    # Transparent, fixed weighted match: required skills 60%, preferred skills 15%,
    # qualification 15%, experience 10%. Missing optional evidence is excluded and weights renormalised.
    weighted: list[tuple[float, float]] = []
    if required: weighted.append((len(matched) / len(required) * 100, 0.60))
    if preferred: weighted.append((len(preferred_matched) / len(preferred) * 100, 0.15))
    if qualification and e.get("qualification"): weighted.append((100.0 if _same(e.get("qualification"), qualification) else 0.0, 0.15))
    if minimum_exp is not None and e.get("experience_years") is not None:
        weighted.append((100.0 if e["experience_years"] >= minimum_exp else max(0, e["experience_years"] / max(minimum_exp, 0.01) * 100), 0.10))
    score = round(sum(v*w for v,w in weighted) / sum(w for _,w in weighted)) if weighted else None

    statuses = [c["status"] for c in checks]
    if "not_met" in statuses: decision = "does_not_meet_all_listed_requirements"
    elif "not_provided" in statuses: decision = "needs_more_information"
    elif checks: decision = "meets_all_listed_requirements"
    else: decision = "requirements_not_supplied"
    explanation = [f"Matched {len(matched)} of {len(required)} required skills." if required else "No required skills were supplied."]
    explanation.append("The compatibility score is a transparent matching heuristic, not a prediction of hiring success.")
    return {"assessment": "job", "target": criteria["job_title"], "decision": decision, "formal_checks": checks,
            "suitability_score": score, "suitability_label": _label(score), "matched_skills": matched,
            "missing_skills": missing, "explanation": explanation,
            "disclaimer": "This is decision support, not an automated hiring decision. Review candidates individually and verify all job requirements."}
