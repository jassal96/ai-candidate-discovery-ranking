"""Measure end-to-end in-memory ranking on repeated, uniquely identified synthetic templates."""

import argparse
import json
from statistics import median
from time import perf_counter

from checks.evaluate import ROOT
from src.ranking.discovery import discover


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default=10000, type=int)
    args = parser.parse_args()
    if args.size < 1:
        parser.error("size must be positive")
    templates = json.loads((ROOT / "candidates.json").read_text(encoding="utf-8"))
    job = json.loads((ROOT / "jobs.json").read_text(encoding="utf-8"))[0]
    rows = [
        dict(templates[i % len(templates)], candidate_id=f"bench-{i:07}") for i in range(args.size)
    ]
    durations = []
    earlier = None
    for i in range(6):
        start = perf_counter()
        result = discover(rows, job)
        elapsed = perf_counter() - start
        order = [row["candidate_id"] for row in result]
        if len(order) != args.size or (earlier and earlier != order):
            raise RuntimeError("Results changed between trials")
        earlier = order
        if i:
            durations.append(elapsed)
        del result
    print(
        json.dumps(
            dict(
                synthetic_rows=args.size,
                templates=len(templates),
                timed_runs=5,
                median_seconds=round(median(durations), 4),
                seconds=[round(x, 4) for x in durations],
            )
        )
    )


if __name__ == "__main__":
    main()
