"""Deterministic shortlist generation with an auditable score breakdown."""

import math

from src.ranking.behavior_score import calculate_behavior_score
from src.ranking.career_score import calculate_career_score
from src.ranking.company_score import calculate_company_score
from src.ranking.experience_score import calculate_experience_score
from src.ranking.skill_score import calculate_skill_score

# Preserve the original challenge weights. These are assumptions, not learned coefficients.
WEIGHTS = dict(
    semantic=0.35, skills=0.20, experience=0.15, behavior=0.20, company=0.05, career=0.05
)


def score(candidate):
    history = candidate["career_history"]
    years = float(candidate["profile"]["years_of_experience"])
    if not math.isfinite(years) or not 0 <= years <= 100:
        raise ValueError("Invalid experience")
    terms = {
        "semantic": float(candidate["semantic_score"]),
        "skills": calculate_skill_score(candidate["skills"]),
        "experience": calculate_experience_score(years),
        "behavior": calculate_behavior_score(candidate["redrob_signals"]),
        "company": calculate_company_score(history),
        "career": calculate_career_score(history),
    }
    if not all(math.isfinite(v) and -1 <= v <= 1 for v in terms.values()):
        raise ValueError("Scores must be finite and normalized")
    contributions = {name: weight * terms[name] for name, weight in WEIGHTS.items()}
    return {
        **candidate,
        "hybrid_score": round(sum(contributions.values()), 4),
        "score_contributions": contributions,
    }


def rank(candidates, limit=100):
    if limit < 1:
        raise ValueError("limit must be positive")
    seen, rows = set(), []
    for index, row in enumerate(candidates):
        try:
            identifier = str(row["candidate_id"]).strip()
            if type(row["candidate_id"]) not in (int, str) or not identifier or identifier in seen:
                raise ValueError("candidate_id must be present and unique")
            seen.add(identifier)
            rows.append(score({**row, "candidate_id": identifier}))
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            raise ValueError(f"Invalid candidate at position {index}: {exc}") from exc
    return sorted(rows, key=lambda row: (-row["hybrid_score"], str(row["candidate_id"])))[:limit]
