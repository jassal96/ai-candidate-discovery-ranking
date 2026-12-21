"""Job-specific retrieval and interpretable reranking for offline experiments."""

from src.ingestion.profiles import parse_job, profiles
from src.retrieval.search import lexical_scores


def discover(records, brief, *, skill_weight=50, model_path=None):
    if type(skill_weight) is not int or not 0 <= skill_weight <= 100:
        raise ValueError("Skill weight must be an integer from 0 to 100")
    job = parse_job(brief)
    rows = profiles(records)
    docs = [
        " ".join(
            [
                row["profile"]["current_title"],
                row["profile"]["summary"],
                *[s["name"] for s in row["skills"]],
            ]
        )
        for row in rows
    ]
    bm25, cosine = lexical_scores(docs, job["job_text"])
    method = "TF-IDF"
    if model_path:
        from src.retrieval.vectors import search_vectors

        cosine = search_vectors(docs, job["job_text"], model_path)
        method = "Embedding"
    for row, keyword, similarity in zip(rows, bm25, cosine, strict=True):
        declared = {s["name"].casefold() for s in row["skills"]}
        matched, missing = [], []
        for skill in job["required_skills"]:
            (matched if skill.casefold() in declared else missing).append(skill)
        coverage = len(matched) / len(job["required_skills"])
        remaining = 100 - skill_weight
        points = {
            "Skills": round(skill_weight * coverage, 2),
            "BM25": round(float(keyword) * remaining * 0.6, 2),
            method: round(float(similarity) * remaining * 0.4, 2),
        }
        total = round(sum(points.values()), 2)
        row.update(
            matched=matched,
            missing=missing,
            points=points,
            hybrid_score=total / 100,
            final_score=total,
            signals={"Skills": coverage, "BM25": float(keyword), method: float(similarity)},
        )
    return sorted(rows, key=lambda row: (-row["final_score"], row["candidate_id"]))
