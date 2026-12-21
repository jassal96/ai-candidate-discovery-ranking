"""Test actual optional libraries with a tiny local BoW encoder and a temporary job."""

import tempfile
from pathlib import Path

from docx import Document
from sentence_transformers import SentenceTransformer
from sentence_transformers.sentence_transformer.modules import BoW

from src.ingestion.profiles import read_brief, read_records
from src.ranking.discovery import discover


def main():
    records = read_records(Path("examples/candidates.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        model = SentenceTransformer(
            modules=[BoW(["python", "retrieval", "ranking", "search", "engineer", "data"])]
        )
        model.save(str(root / "model"))
        doc = Document()
        doc.add_paragraph("Python ranking and retrieval")
        doc.save(root / "job.docx")
        job = read_brief(root / "job.docx", ["Python", "Ranking"])
        rows = discover(records, job, model_path=root / "model")
        assert len(rows) == len(records)
        assert rows[0]["points"]["Embedding"] > 0
        assert len({r["candidate_id"] for r in rows}) == len(records)
        assert rows[-1]["points"]["Embedding"] == 0
        print("DOCX and local SentenceTransformer → Chroma → ranking passed")


if __name__ == "__main__":
    main()
