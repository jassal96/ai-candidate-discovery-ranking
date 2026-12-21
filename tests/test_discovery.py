import json
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from checks.evaluate import evaluate
from main import main
from src.ingestion.profiles import read_records
from src.output.generate_submission import shortlist
from src.ranking.discovery import discover
from src.retrieval.search import lexical_scores
from src.retrieval.vectors import search_vectors
from src.utils.prompt_builder import build_prompt

ROOT = Path(__file__).resolve().parents[1]
PEOPLE = json.loads((ROOT / "examples/candidates.json").read_text())
JOBS = json.loads((ROOT / "examples/jobs.json").read_text())


@pytest.mark.parametrize("i,expected", enumerate(["P-001", "P-006", "P-003", "P-004"]))
def test_job_specific_results(i, expected):
    records = deepcopy(PEOPLE)
    out = discover(records, JOBS[i])
    assert out[0]["candidate_id"] == expected
    assert out == discover(records[::-1], JOBS[i])
    assert records == PEOPLE
    for row in out:
        assert 0 <= row["final_score"] <= 100
        assert row["final_score"] == round(sum(row["points"].values()), 2)
        assert sorted(row["matched"] + row["missing"]) == sorted(JOBS[i]["required_skills"])


def test_exact_skill_names_and_unicode():
    brief = {
        "job_text": "developer",
        "required_skills": ["C", "C++", "Java", "PYTHON", "python", "SQL"],
    }
    profile = {**PEOPLE[0], "skills": [" C++ ", "Javascript", "Ｐｙｔｈｏｎ", "NoSQL"]}
    row = discover([profile], brief, skill_weight=100)[0]
    assert row["matched"] == ["C++", "PYTHON"]
    assert row["final_score"] == 40


def test_absent_terms_no_matches_and_stable_ties():
    rows = discover(PEOPLE[::-1], {"job_text": "mineralogy", "required_skills": ["graphite"]})
    assert all(r["final_score"] == 0 for r in rows)
    assert [r["candidate_id"] for r in rows] == sorted(r["candidate_id"] for r in rows)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        [],
        [1],
        {},
        [{"profile": {}}],
        [PEOPLE[0], PEOPLE[0]],
        [PEOPLE[0], dict(PEOPLE[0], candidate_id=" P-001 ")],
        [dict(PEOPLE[0], candidate_id="=formula")],
        [dict(PEOPLE[0], skills="Python")],
        [dict(PEOPLE[0], profile={"current_title": "test", "years_of_experience": float("nan")})],
    ],
)
def test_input_contract(bad):
    with pytest.raises(ValueError):
        discover(bad, JOBS[0])


@pytest.mark.parametrize(
    "job",
    [
        {},
        {"job_text": "?", "required_skills": ["SQL"]},
        {"job_text": "Job", "required_skills": []},
        {"job_text": "   ", "required_skills": ["SQL"]},
    ],
)
def test_bad_brief(job):
    with pytest.raises(ValueError):
        discover(PEOPLE, job)


def test_proxy_fields_excluded_from_search_prompt_and_export():
    profiles = deepcopy(PEOPLE)
    row = profiles[0]
    row["profile"].update(current_company="PrivateCorp", age=55, years_of_experience=45)
    row.update(email="private@example.invalid", redrob_signals={"github_activity_score": 999})
    out = discover(profiles, JOBS[0])
    assert [r["points"] for r in out] == [r["points"] for r in discover(PEOPLE, JOBS[0])]
    prompt = build_prompt(JOBS[0], out[0])
    for term in [
        "PrivateCorp",
        "private@example.invalid",
        "P-001",
        "years_of_experience",
        "summary",
    ]:
        assert term not in prompt
    assert "PrivateCorp" not in json.dumps(out)
    assert row["profile"]["summary"] not in shortlist(out)


def test_bm25_matches_reference():
    docs = ["python python database", "database", "python other", "java"]
    bm, tf = lexical_scores(docs, "python")
    for idx, doc in enumerate(docs):
        freq = doc.split().count("python")
        expected = freq / (freq + 1.5 * (0.25 + 0.75 * len(doc.split()) / 1.75))
        assert bm[idx] == pytest.approx(expected)
    assert tf[0] > tf[2] > tf[1] == 0


def test_ranking_weight_extremes():
    text = discover(PEOPLE, JOBS[0], skill_weight=0)
    skill = discover(PEOPLE, JOBS[0], skill_weight=100)
    assert all(r["points"]["Skills"] == 0 for r in text)
    assert all(r["points"]["BM25"] == r["points"]["TF-IDF"] == 0 for r in skill)
    with pytest.raises(ValueError):
        discover(PEOPLE, JOBS[0], skill_weight=101)


def test_sparse_unknown_text():
    bm, tf = lexical_scores(["java", "sql"], "python")
    assert not bm.any() and not tf.any()


def test_jsonl_and_csv(tmp_path):
    source = tmp_path / "records.jsonl"
    text = "\n".join(map(json.dumps, PEOPLE))
    source.write_text(text)
    assert read_records(text) == PEOPLE
    output = tmp_path / "shortlist.csv"
    job = tmp_path / "job.txt"
    job.write_text("web accessibility React")
    main(
        [
            "--input",
            str(source),
            "--output",
            str(output),
            "--limit",
            "2",
            "--job",
            str(job),
            "--skills",
            "React, CSS",
        ]
    )
    rows = output.read_text().splitlines()
    assert len(rows) == 3 and rows[1].startswith("1,P-003,")
    with pytest.raises(SystemExit):
        main(["--output", str(output)])
    assert output.read_text().splitlines() == rows


def test_legacy_cli_and_no_overwrite(tmp_path):
    target = tmp_path / "results.json"
    main(["--challenge", "--output", str(target), "--limit", "1"])
    assert json.loads(target.read_text())[0]["candidate_id"] == "sample-c"
    with pytest.raises(SystemExit):
        main(["--input", str(target), "--output", str(target)])


def test_eval_synthetic_regression():
    result = evaluate()
    assert len(result) == 5
    assert result["Mean"]["Combined"] == pytest.approx(0.9983, abs=0.0001)


@pytest.mark.parametrize("incomplete", [True, False])
def test_vector_order_and_cleanup(incomplete):
    class Encoder:
        def encode(self, docs, **kwargs):
            return np.ones((len(docs), 3))

    class DB:
        deleted = False

        def create_collection(self, name, **kwargs):
            return self

        def add(self, **kwargs):
            pass

        def query(self, **kwargs):
            if incomplete:
                return {"ids": [["1"]], "distances": [[0.1]]}
            return {"ids": [["1", "0"]], "distances": [[0.1, 0.7]]}

        def delete_collection(self, name):
            self.deleted = True

    db = DB()

    def run():
        return search_vectors(["first", "second"], "role", None, encoder=Encoder(), client=db)

    if incomplete:
        with pytest.raises(ValueError):
            run()
    else:
        assert run() == pytest.approx([0.3, 0.9])
    assert db.deleted


def test_ignores_number_of_times_skills_are_repeated():
    record = PEOPLE[0]
    duplicate = {**record, "skills": record["skills"] * 3}
    assert discover([record], JOBS[0]) == discover([duplicate], JOBS[0])


def test_synthetic_brief_file(tmp_path):
    path = tmp_path / "results.json"
    main(
        ["--job", str(ROOT / "examples/brief.txt"), "--skills", "Python,SQL", "--output", str(path)]
    )
    result = json.loads(path.read_text())
    assert result[0]["candidate_id"] == "P-010"
