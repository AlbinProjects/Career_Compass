"""Transparent candidate-to-vacancy comparison helpers.

This module produces assistive evidence summaries only. It is not a trained
hiring classifier and must not be used to automatically accept or reject people.
"""
from __future__ import annotations

import re
from typing import Any


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).strip()


def _matches(target: str, values: list[str]) -> bool:
    target_norm = _normalise(target)
    return bool(target_norm) and any(
        target_norm == _normalise(value)
        or (len(target_norm) > 2 and (target_norm in _normalise(value) or _normalise(value) in target_norm))
        for value in values
    )


def build_candidate_match_report(analysis: Any, job: dict[str, Any], semantic_similarity: float) -> dict[str, Any]:
    required = job.get("required_skills") or []
    preferred = job.get("preferred_skills") or []
    extracted = list(getattr(analysis, "extracted_skills", []) or [])
    matched = [skill for skill in required if _matches(skill, extracted)]
    missing = [skill for skill in required if skill not in matched]
    preferred_matched = [skill for skill in preferred if _matches(skill, extracted)]

    similarity = max(0.0, min(1.0, float(semantic_similarity)))
    components: dict[str, Any] = {}
    weighted: list[tuple[float, float]] = []
    if required:
        score = round(100 * len(matched) / len(required))
        components["required_skill_coverage"] = {"score": score, "weight": 0.60, "matched": matched, "missing": missing}
        weighted.append((score, 0.60))
    if preferred:
        score = round(100 * len(preferred_matched) / len(preferred))
        components["preferred_skill_coverage"] = {"score": score, "weight": 0.10, "matched": preferred_matched}
        weighted.append((score, 0.10))
    components["semantic_similarity"] = {
        "score": round(similarity * 100),
        "weight": 0.30,
        "method": "all-MiniLM-L6-v2 cosine similarity",
    }
    weighted.append((similarity * 100, 0.30))
    total_weight = sum(weight for _, weight in weighted)
    match_score = round(sum(value * weight for value, weight in weighted) / total_weight) if total_weight else None
    for component in components.values():
        component["effective_weight"] = round(component["weight"] / total_weight, 4) if total_weight else 0.0

    qualification = job.get("qualification")
    qualification_evidence = getattr(analysis, "highest_qualification", None)
    if qualification:
        components["qualification_evidence"] = {
            "required": qualification,
            "found_in_resume": qualification_evidence,
            "status": "evidence_found" if qualification_evidence and (_normalise(qualification) in _normalise(qualification_evidence) or _normalise(qualification_evidence) in _normalise(qualification)) else ("not_found_in_resume" if qualification_evidence else "not_provided"),
            "included_in_match_score": False,
        }
    minimum_experience = job.get("experience_min_years")
    experience_evidence = getattr(analysis, "total_experience_years", None)
    if minimum_experience is not None and float(minimum_experience) > 0:
        experience_status = "not_provided" if experience_evidence is None else ("at_least_listed_minimum" if float(experience_evidence) >= float(minimum_experience) else "below_listed_minimum")
        components["experience_evidence"] = {
            "required_years": float(minimum_experience),
            "resume_estimate_years": experience_evidence,
            "status": experience_status,
            "included_in_match_score": False,
        }

    return {
        "match_score": match_score,
        "components": components,
        "matched_required_skills": matched,
        "missing_required_skills": missing,
        "matched_preferred_skills": preferred_matched,
        "resume_summary": getattr(analysis, "resume_summary", ""),
        "experience_highlights": list(getattr(analysis, "experience_highlights", []) or []),
        "education_summary": list(getattr(analysis, "education_summary", []) or []),
        "highest_qualification": getattr(analysis, "highest_qualification", None),
        "total_experience_years": getattr(analysis, "total_experience_years", None),
        "improvement_suggestions": list(getattr(analysis, "improvement_suggestions", []) or []),
        "limitations": list(getattr(analysis, "limitations", []) or []),
        "generated_by": "Gemini + Sentence Transformers + deterministic skill matching",
        "human_review_required": True,
        "notice": (
            "This is an assistive comparison, not a hiring recommendation or prediction of job performance. "
            "Skill absence from a resume is not proof the candidate lacks that skill. Recruiters must review "
            "the original evidence and assess candidates individually."
        ),
    }
