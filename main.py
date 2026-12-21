"""Rank synthetic profiles or authorized JSON/JSONL records against a local job brief."""

import argparse
import json
from pathlib import Path

from src.ingestion.profiles import read_brief, read_records
from src.output.generate_submission import shortlist
from src.ranking.discovery import discover
from src.ranking.hybrid_ranker import rank

EXAMPLES = Path(__file__).parent / "examples"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, help="JSON array or JSONL, defaults to the synthetic demo"
    )
    parser.add_argument(
        "--output", type=Path, help="New .csv summary or .json results, defaults to console"
    )
    job = parser.add_mutually_exclusive_group()
    job.add_argument("--role", type=int, choices=range(1, 5), help="Example role 1–4")
    job.add_argument("--job", type=Path, help="UTF-8 text or a trusted local DOCX")
    job.add_argument(
        "--challenge", action="store_true", help="Reproduce the legacy six-factor rubric"
    )
    parser.add_argument("--skills", help="Comma-separated required skills for --job")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--skill-weight", type=int, default=50)
    parser.add_argument("--model", type=Path, help="Optional local SentenceTransformer directory")
    parser.add_argument(
        "--hosted-review",
        type=int,
        choices=range(1, 21),
        metavar="1-20",
        help="Explicitly send job, roles and skills to Groq for up to N rows. May incur costs.",
    )
    args = parser.parse_args(argv)
    if bool(args.job) != bool(args.skills):
        parser.error("Use --job and --skills together")
    if args.limit < 1:
        parser.error("--limit must be positive")
    if args.output and (
        args.output.exists()
        or args.output.is_symlink()
        or args.output.suffix not in {".json", ".csv"}
    ):
        parser.error("Choose a new .json or .csv path")
    if args.challenge and (
        args.hosted_review
        or args.model
        or args.skill_weight != 50
        or (args.output and args.output.suffix == ".csv")
    ):
        parser.error("Challenge mode only supports input, limit and JSON output")
    try:
        source = args.input or EXAMPLES / ("profiles.json" if args.challenge else "candidates.json")
        records = read_records(source.read_text(encoding="utf-8-sig"))
        if args.challenge:
            rows = rank(records, args.limit)
        else:
            brief = (
                read_brief(args.job, args.skills.split(","))
                if args.job
                else json.loads((EXAMPLES / "jobs.json").read_text(encoding="utf-8"))[
                    (args.role or 1) - 1
                ]
            )
            rows = discover(records, brief, skill_weight=args.skill_weight, model_path=args.model)[
                : args.limit
            ]
            if args.hosted_review:
                from src.ranking.groq_reranker import review

                rows = review(rows, brief, args.hosted_review, Path("artifacts/review-cache.json"))
        if args.output:
            content = (
                shortlist(rows)
                if args.output.suffix == ".csv"
                else json.dumps(rows, indent=2, allow_nan=False)
            )
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8", newline="") as stream:
                stream.write(content)
            print(f"Saved {len(rows)} ranked profiles.")
        else:
            for i, row in enumerate(rows, 1):
                print(
                    f"{i:3}  {row['candidate_id']:16} {100 * row['hybrid_score'] if args.challenge else row['final_score']:.2f}"
                )
    except (ValueError, OSError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
