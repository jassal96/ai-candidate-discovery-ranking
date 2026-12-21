"""Parse the supported challenge fields, discarding fields outside the search contract."""

import json
import math
import re
import unicodedata
from pathlib import Path


def clean(text, field, maximum=20000):
    if not isinstance(text, str):
        raise ValueError(f"Expected text for {field}")
    text = " ".join(unicodedata.normalize("NFKC", text).split())
    if not text or len(text) > maximum:
        raise ValueError(f"{field} requires 1–{maximum} characters")
    return text


def skills(values):
    if not isinstance(values, list) or len(values) > 200:
        raise ValueError("Expected up to 200 skills")
    unique = {}
    for item in values:
        value = clean(item.get("name") if isinstance(item, dict) else item, "skill", 80)
        unique.setdefault(value.casefold(), value)
    return list(unique.values())


def parse_job(raw):
    if not isinstance(raw, dict):
        raise ValueError("Expected a job object")
    required = skills(raw.get("required_skills"))
    if not required:
        raise ValueError("Add at least one required skill")
    return {"job_text": clean(raw.get("job_text"), "job description"), "required_skills": required}


def parse_profile(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("profile"), dict):
        raise ValueError("Expected a profile object")
    key = raw.get("candidate_id")
    if type(key) not in (str, int) or not re.fullmatch(r"[\w][\w.-]{0,79}", str(key).strip()):
        raise ValueError("Use a pseudonymous ID with letters, digits, dots, underscores or hyphens")
    profile = raw["profile"]
    title = clean(profile.get("current_title"), "role", 160)
    summary = clean(profile.get("summary") or profile.get("headline") or title, "summary")
    years = profile.get("years_of_experience")
    if years is not None and (
        type(years) not in (int, float) or not 0 <= years <= 100 or not math.isfinite(years)
    ):
        raise ValueError("Invalid years of experience")
    return {
        "candidate_id": str(key).strip(),
        "profile": {"current_title": title, "summary": summary, "years_of_experience": years},
        "skills": [{"name": name} for name in skills(raw.get("skills", []))],
    }


def profiles(records):
    if not isinstance(records, list) or not records:
        raise ValueError("Expected a nonempty array of profiles")
    seen = set()
    result = []
    for i, raw in enumerate(records, 1):
        try:
            row = parse_profile(raw)
            if row["candidate_id"] in seen:
                raise ValueError("Duplicate candidate ID")
            seen.add(row["candidate_id"])
            result.append(row)
        except ValueError as exc:
            raise ValueError(f"Profile {i}: {exc}") from exc
    return sorted(result, key=lambda row: row["candidate_id"])


def read_records(text):
    if text.lstrip().startswith("["):
        return json.loads(text)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def read_brief(path, required):
    if Path(path).suffix.lower() == ".docx":
        from docx import Document

        text = "\n".join(p.text for p in Document(path).paragraphs)
    else:
        text = Path(path).read_text(encoding="utf-8-sig")
    return parse_job({"job_text": text, "required_skills": required})
