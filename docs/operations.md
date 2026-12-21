# Running a review safely

## Input contract

Use UTF-8 with one JSON object per line or one array of objects. The dashboard accepts files up to 4 MB and 2,000 records. The CLI operates in memory. Use a trusted, anonymized export.

```json
{
  "candidate_id": "P-101",
  "profile": {
    "current_title": "Backend engineer",
    "summary": "Built search APIs and query monitoring.",
    "years_of_experience": 4
  },
  "skills": [{"name": "Python"}, {"name": "SQL"}]
}
```

- Each ID must be unique after whitespace trimming. Use a pseudonym of up to 80 characters. The first character must be a word character. Remaining characters may also include dots or hyphens.
- A title is required. If summary is missing, the headline or title supplies fallback text. Experience is optional and must be numeric between 0 and 100 when present. The default algorithm ignores it.
- Skills may be names or objects with a name. Matching normalizes Unicode, whitespace and case. Repeated skills count once. Java and JavaScript stay distinct. The system avoids guessing at abbreviations. Review synonyms and missing skills manually.
- A job requires nonempty text and at least one skill. `--role` selects a bundled example. `--job` and `--skills` work together. An optional `--skill-weight` is an integer from 0 to 100.
- Search uses a profile's role, summary and named skills. Remove identifying and sensitive text before use. No redaction of arbitrary prose is guaranteed. The dashboard reads its current upload in memory and never loads results from other runs.

## Optional integrations

Install `python -m pip install -r requirements.txt` in a separate Python 3.12 environment for local model, DOCX or remote features. For a CPU-only Linux install, first run `python -m pip install torch==2.12.0 --index-url https://download.pytorch.org/whl/cpu`. The default demo uses none of these extra packages.

**Document input.** The CLI reads nonempty paragraphs from trusted DOCX job descriptions with python-docx. Tables, scanned images, PDF résumés and OCR are outside the parser contract.

**Vector retrieval.** Pass `--model /path/to/local/model` for a trusted SentenceTransformer directory, such as an authorized local BGE model. [The adapter](../src/retrieval/vectors.py) loads local files with remote code disabled. It builds a fresh in-memory Chroma collection with cosine distance and stores positions and vectors. It joins results by position, checks completeness, clips negative similarity to zero and deletes the collection after the query. This mode replaces TF-IDF and retains BM25 and skill coverage. It retrieves the whole collection to score every profile. Large collections would require a measured shortlist retrieval stage.

**Hosted review.** The only opt-in flag is `--hosted-review N`, where N is 1–20. The process reads `GROQ_API_KEY` from its environment. There is no default key or automatic .env loading. The CLI sends the selected job text and skill requirements, role title and up to 60 skill names through the Groq SDK. This can incur charges. Only enable it with permission for that data and provider. Untrusted fields may affect model responses. Check every explanation. The dashboard never reads a key or makes this call.

[The adapter](../src/ranking/groq_reranker.py) blends 60% of the local points with 40% of a valid hosted score. It reviews only the top N within the local limit before sorting again. Unreviewed rows retain their original points, so scores can have different origins. JSON distinguishes the baseline contributions, hosted score, reasoning and final score. Malformed or unavailable responses preserve local scores. The cache in `artifacts/review-cache.json` uses a digest of the model and prompt as the lookup key. The explanations are plain text and may contain sensitive information. Protect and expire this directory like any other data export.

**Original rubric.** `python main.py --challenge` consumes [pre-scored synthetic profiles](../examples/profiles.json) with similarity, engagement and career fields. The historical equation weights semantic relevance 35%, skills 20%, behavior 20%, experience 15%, company 5% and career 5%. Company and engagement are problematic proxies. Use this only to reproduce the challenge experiment. It can produce signed contributions. The old fixed years-of-experience filter and persistent index scripts are excluded from the primary workflow.

## Verification

The [workflow](../.github/workflows/checks.yml) runs Ruff, pytest, evaluation and a Docker-based Chromium smoke test. It uses generated profiles and no provider credentials. To reproduce browser checks locally, start the app, install Playwright in a test environment and run the following commands from the project root in another terminal.

```bash
python -m pip install playwright
python -m playwright install chromium
python -m checks.browser
```

Use `--screenshots` to refresh the two synthetic screenshots in this repository. Use `--port` for a different local port. The browser exercises comparison, sensitivity, job changes, filtering, CSV download, malformed input and recovery. It also checks the layout at 390 pixels.

Run `python -m checks.integrations` after installing the optional dependencies. The check builds a tiny bag-of-words SentenceTransformer in a temporary directory, loads a generated DOCX and runs Chroma. This tests the integration, without making claims about the quality of a pretrained BGE model. Provider behavior is covered by test doubles. No paid calls are required.

## Deployment limits

The Docker configuration binds the host port to loopback. Keep the demo private. Before any multi-user deployment, implement authentication, per-user data isolation, encrypted storage and transport, retention controls, and incident handling. Assess accessibility, score sensitivity and bias with independent reviewers before considering real applicant records.
