"""Minimal spreadsheet-safe exports for shortlist review."""

import csv
import io


def shortlist(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["rank", "candidate_id", "score", "matched_count", "required_count"])
    for i, row in enumerate(rows, 1):
        key = str(row["candidate_id"])
        if key.lstrip().startswith(("=", "+", "-", "@")):
            key = "'" + key
        writer.writerow(
            [
                i,
                key,
                f"{row['final_score']:.2f}",
                len(row["matched"]),
                len(row["matched"]) + len(row["missing"]),
            ]
        )
    return stream.getvalue()
