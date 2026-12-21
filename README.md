# AI Candidate Discovery & Ranking

[![Candidate discovery checks](https://github.com/jassal96/ai-candidate-discovery-ranking/actions/workflows/checks.yml/badge.svg)](https://github.com/jassal96/ai-candidate-discovery-ranking/actions/workflows/checks.yml)

Explore how a job description, a list of required skills and a scoring rule change the order of a shortlist. Run the Python CLI or use the Streamlit dashboard to compare profiles and inspect each point.

![Search engineer shortlist with evidence for the second result](docs/shortlist.png)

**Try this first.** Select **Search engineer** and inspect **P-009**. The profile lists four of the five required skills. Its score of 58.23 combines 40.00 skill points, 8.20 BM25 points and 10.03 TF-IDF points. Open **Compare profiles** to see the evidence side by side. Switch to **Data engineer** and the leading profile changes from P-001 to P-006.

The demo uses 12 fictional profiles and four job briefs. It requires no credentials, private files or downloaded model. This is a retrieval experiment. It has no validated relationship to hiring outcomes and should never automatically reject applicants.

## Run locally

Use Python 3.12 in a fresh environment. On Windows, activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python main.py --limit 3
python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501). For the containerized demo, run `docker compose up --build` from this directory. The compose file publishes the port on loopback. The [Dockerfile](Dockerfile) runs the app as a non-root user.

### Search a different role

Choose **Custom brief** in the dashboard or run the CLI against a text file. Uploaded profiles must be structured JSON or JSONL like [the examples](examples/candidates.json). A résumé PDF must first be converted into this schema. The CLI accepts a DOCX job description with the optional dependencies.

```bash
python main.py --role 2 --limit 3 --output artifacts/shortlist.csv
python main.py --input examples/candidates.json --job examples/brief.txt --skills "Python,SQL" --output artifacts/review.json
python main.py --skill-weight 0 --limit 3
```

CSV exports contain only ranks, IDs, points and skill counts. JSON exports contain profile text and score details. Use a new path for each run. The CLI refuses to overwrite existing results. See [data formats, configuration and provider boundaries](docs/operations.md).

## Ranking design

An opaque score makes it difficult to tell whether a result came from an exact requirement or general similarity. Both entry points call the same [ranking function](src/ranking/discovery.py). Each returned profile carries its evidence, the raw signals and their weighted contributions.

```mermaid
flowchart LR
    A[Profiles and job brief] --> B[Validate and deduplicate skills]
    B --> C[Exact skill coverage]
    B --> D[Sparse BM25]
    B --> E[TF-IDF cosine or local embeddings]
    C --> F[Sum weighted points]
    D --> F
    E --> F
    F --> G[Compare and export]
    F --> H[Optional hosted review via CLI]
```

| Default signal | Maximum points | What the signal measures |
|---|---:|---|
| Skill coverage | 50 | Fraction of distinct requirements explicitly listed in the skills array |
| BM25 | 30 | Query-term matches with document-length normalization and diminishing returns for repetition |
| TF-IDF cosine | 20 | Directional similarity of the job text and the profile's title, summary and skills |

The [sparse implementation](src/retrieval/search.py) fits vocabulary and IDF on profiles only. It compares each profile with one query. BM25 uses `k1=1.5` and `b=0.75`. The normalization bound sums each in-vocabulary query term's maximum contribution. Unseen queries receive zero text points. Points are rounded to two decimals per signal, then summed and sorted by descending total and ascending ID.

The **Rank sensitivity** view compares the current ordering with skills-only and text-only rankings. The slider rescales the remaining text weight in a 60/40 split. Skill filters run after scoring. Changing the underlying profile pool can change IDF and therefore scores.

[See the comparison view](docs/compare.png) · [Example job briefs](examples/jobs.json) · [Input validation](src/ingestion/profiles.py) · [Test suite](tests/)

## Evaluation

```bash
python -m pytest -q
ruff check .
ruff format --check .
python -m checks.evaluate
python -m checks.benchmark --size 10000
```

The [evaluation](checks/evaluate.py) measures how close each top-five ordering is to the graded [synthetic judgments](examples/judgments.json). NDCG@5 uses linear gains from 0 to 3 and averages ties. Each job has equal weight. Unlisted profiles receive grade zero.

| Method | Mean synthetic NDCG@5 |
|---|---:|
| Skills only | 0.9911 |
| BM25 alone | 0.9426 |
| TF-IDF alone | 0.9426 |
| Combined | 0.9983 |

The examples and judgments were designed together. With only four queries and skills alone close to the ceiling, this comparison is useful for regression testing. It cannot establish a general ranking improvement, fairness or hiring accuracy. A stronger evaluation needs independently labeled jobs and held-out profiles.

On a local Linux CPU run with Python 3.12, the [benchmark](checks/benchmark.py) ranked 10,000 rows in **0.2385 s median** across five timed trials after one warm-up. It repeats the 12 short templates under distinct IDs and verifies identical ordering. The timer includes validation, vectorization, scoring and sorting. It excludes startup, disk reads, model inference, browser rendering and network calls. Results will vary by machine and input diversity.

## What changed from the challenge prototype

The earlier CLI printed a placeholder and the dashboard waited for precomputed results. This version shares one offline workflow, adds a role-specific rubric, checks duplicate IDs and preserves existing outputs. The original six-signal experiment is available through `python main.py --challenge`. Company names, activity signals and years of experience have no explicit weight in the new default formula. Titles and free text can still contain proxies.

The optional local SentenceTransformer and Chroma path and the opt-in Groq path are described in [operations](docs/operations.md). The browser never starts a hosted review. Run only on approved data in a private environment. The dashboard has no user authentication.

## Development and attribution

For changes, include a small synthetic fixture, a regression test and a description of the score impact. Keep profiles and provider outputs out of Git. The next research priority is to compare signals across independent queries with blind relevance labels.

The source project is an educational hackathon prototype. Its README credits **Preetinder Singh** and its settings page credits **Harjot Singh**. Both source credits are retained here. Individual contributions and redistribution rights have not been independently verified. No new license is granted.
