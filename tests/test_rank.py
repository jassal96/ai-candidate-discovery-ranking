import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.ranking.groq_reranker import rerank
from src.ranking.hybrid_ranker import rank

ROWS = json.loads((Path(__file__).parents[1] / "examples/profiles.json").read_text())


def test_order_contributions_and_input_immutability():
    out = rank(ROWS, 2)
    assert [r["candidate_id"] for r in out] == ["sample-c", "sample-a"]
    assert "hybrid_score" not in ROWS[0]
    for row in out:
        assert round(sum(row["score_contributions"].values()), 4) == row["hybrid_score"]


def test_ties_and_empty_skills():
    a = {**ROWS[0], "skills": [{"name": " "}]}
    b = {**a, "candidate_id": "b"}
    assert rank([a, b]) == rank([b, a])
    assert rank([a])[0]["score_contributions"]["skills"] == 0


def test_validation():
    with pytest.raises(ValueError):
        rank([ROWS[0], ROWS[0]])
    with pytest.raises(ValueError):
        rank([{**ROWS[0], "semantic_score": float("nan")}])


def test_invalid_provider_score_falls_back_and_retries(tmp_path):
    client = Mock()
    send = client.chat.completions.create
    out = Mock()
    send.return_value.choices = [out]
    rows = rank(ROWS, 1)
    path = tmp_path / "cache.json"
    job = {"job_text": "Python", "title": "Engineer", "job_title": "Engineer"}
    out.message.content = '{"overall_score": 150}'
    assert rerank(rows, job, client, path)[0]["llm_score"] is None
    assert not path.exists()
    out.message.content = '{"overall_score": 90}'
    for _ in range(2):
        assert rerank(rows, job, client, path)[0]["llm_score"] == 90
    assert send.call_count == 2
    rerank(rows, {"job_text": "Different role"}, client, path)
    assert send.call_count == 3


def test_promotion_requires_two_roles():
    from src.ranking.career_score import calculate_career_score

    assert calculate_career_score([{"title": "Senior Engineer"}]) == 0
    assert calculate_career_score([{"title": "Senior Engineer"}, {"title": "Engineer"}]) == 1


def test_substrings_do_not_count_as_skills():
    from src.ranking.skill_score import calculate_skill_score

    assert calculate_skill_score([{"name": "roadmap"}, {"name": "p"}]) == 0
    assert calculate_skill_score([{"name": "Python programming"}]) > 0


@pytest.mark.parametrize("value", ["true", '"95"', "-1", "null", "1e400"])
def test_malformed_review_is_not_cached(tmp_path, value):
    client = Mock()
    reply = Mock()
    reply.message.content = '{"overall_score":' + value + "}"
    client.chat.completions.create.return_value.choices = [reply]
    path = tmp_path / "results.json"
    rows = rank(ROWS, 1)
    out = rerank(rows, {"job_text": "Python"}, client, path)
    assert out[0]["llm_score"] is None
    assert out[0]["final_score"] == pytest.approx(100 * rows[0]["hybrid_score"])
    assert not path.exists()


def test_api_key_is_required_only_for_opt_in(monkeypatch, tmp_path):
    from src.ranking.groq_reranker import review

    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        review([], {}, 1, tmp_path / "results.json")
