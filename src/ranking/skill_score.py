import re

REQUIRED_SKILLS = {
    "embeddings",
    "retrieval",
    "ranking",
    "vector database",
    "hybrid search",
    "python",
    "llm",
    "fine-tuning",
    "evaluation",
    "ndcg",
    "mrr",
    "map",
}


def calculate_skill_score(candidate_skills: list[dict]):
    skills = {
        skill["name"].strip().lower() for skill in candidate_skills if skill.get("name", "").strip()
    }

    # Avoid treating fragments like "map" in "roadmap" as a skill match.
    matches = sum(
        any(re.search(r"\b" + re.escape(req) + r"s?\b", skill) for skill in skills)
        for req in REQUIRED_SKILLS
    )
    return matches / len(REQUIRED_SKILLS)
