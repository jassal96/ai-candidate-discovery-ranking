"""A small synthetic regression benchmark with explicit relevance judgments."""

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import ndcg_score

from src.ranking.discovery import discover

ROOT = Path(__file__).resolve().parents[1] / "examples"


def evaluate():
    def load(name):
        return json.loads((ROOT / f"{name}.json").read_text(encoding="utf-8"))

    records, jobs, labels = load("candidates"), load("jobs"), load("judgments")
    reports = {}
    for job in jobs:
        rows = discover(records, job)
        grades = labels[job["title"]]
        if set(grades) - {r["candidate_id"] for r in rows}:
            raise ValueError("Unknown profile in relevance judgments")
        y = [[grades.get(r["candidate_id"], 0) for r in rows]]
        methods = {name: [r["signals"][name] for r in rows] for name in rows[0]["signals"]}
        methods["Combined"] = [r["final_score"] for r in rows]
        reports[job["title"]] = {
            name: float(ndcg_score(y, [values], k=5)) for name, values in methods.items()
        }
    reports["Mean"] = {
        name: float(np.mean([scores[name] for scores in reports.values()])) for name in methods
    }
    return reports


if __name__ == "__main__":
    for job, values in evaluate().items():
        print(f"{job:20}", "   ".join(f"{k} {v:.4f}" for k, v in values.items()))
