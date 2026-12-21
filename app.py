"""Local, session-scoped candidate discovery workbench."""

from html import escape

import streamlit as st

from dashboard_data import ROOT, evidence, example, render_list
from src.ingestion.profiles import read_records
from src.output.generate_submission import shortlist
from src.ranking.discovery import discover

st.set_page_config(page_title="Candidate discovery", layout="wide")
st.html(ROOT / "style.css")
jobs = {job["title"]: job for job in example("jobs")}
with st.sidebar:
    st.header("Search settings")
    upload = st.file_uploader("Authorized profiles", type=["json", "jsonl"])
    st.caption(
        "Use pseudonymous IDs. Clear the file to return to synthetic data. No sign-in is provided."
    )
    weight = st.slider("Skill weight (%)", 0, 100, 50, 5)
    st.caption("The remaining points are split 60% BM25 and 40% TF-IDF.")
    st.markdown("**How to use this demo**")
    st.write(
        "Switch roles, inspect a profile, then change the skill weight to see which ranks move."
    )
    st.caption("Only the CLI can enable hosted review. No provider is called here.")

source = "Local upload" if upload else "Synthetic data"
st.html(
    f'<div class="brand"><span class="logo"><i></i><i></i><i></i></span>Candidate discovery<small>{source} · Offline</small></div>'
)
a, b, c = st.columns([1.5, 1.15, 1])
role = a.selectbox("Job brief", [*jobs, "Custom brief"])
minimum = b.selectbox(
    "Skill coverage",
    [0, 25, 50, 75, 100],
    format_func=lambda x: f"At least {x}%" if x else "Any coverage",
)
count = c.selectbox("Show profiles", [5, 10, 25, 50], index=1)
if role in jobs:
    brief = jobs[role]
else:
    text = st.text_area("Job description", max_chars=5000)
    skill_text = st.text_input("Required skills, separated by commas", max_chars=500)
    if not text.strip() or not skill_text.strip():
        st.info("Enter the job description and at least one required skill.")
        st.stop()
    brief = {"job_text": text, "required_skills": skill_text.split(",")}
try:
    records = (
        read_records(upload.getvalue().decode("utf-8-sig")) if upload else example("candidates")
    )
    if isinstance(records, list) and len(records) > 2000:
        raise ValueError("Use the CLI for collections above 2,000 profiles.")
    ranked = discover(records, brief, skill_weight=weight)
except (ValueError, RecursionError) as exc:
    st.error(
        "Check the file structure and text encoding."
        if isinstance(exc, (UnicodeError, RecursionError))
        else str(exc)
    )
    st.stop()
for i, row in enumerate(ranked, 1):
    row["rank"] = i
filtered = [r for r in ranked if r["signals"]["Skills"] * 100 >= minimum]
matches = sum(not r["missing"] for r in ranked)
st.html(f"""<div class="brief"><div><div class="kicker">ROLE REQUIREMENTS</div>
<h2>{escape(role)}</h2><p>{escape(brief["job_text"])}</p></div>
<div class="numbers"><div><strong>{len(ranked)}</strong>Profiles</div>
<div><strong>{matches}</strong>All skills listed</div><div><strong>{weight}%</strong>Skill weight</div></div></div>""")
view = (
    st.segmented_control(
        "View",
        ["Shortlist", "Compare profiles", "Rank sensitivity", "Method"],
        default="Shortlist",
        label_visibility="collapsed",
    )
    or "Shortlist"
)
if view == "Method":
    st.subheader("How to read the score")
    st.write("Required skills", brief["required_skills"])
    st.markdown(f"""- **Skills · {weight} points** — fraction of unique requirements explicitly listed, using exact case-insensitive matches.
- **BM25 · {(100 - weight) * 0.6:g} points** — term matching with length normalization and diminishing returns for repeated terms.
- **TF-IDF · {(100 - weight) * 0.4:g} points** — cosine similarity between the job description and the profile text.

The individual points are rounded to two decimals before summing. IDs break ties. The selected filter is applied after scoring. A skill missing from a profile may still be known. Scores depend on the pool of profiles and do not estimate job performance.""")
    st.stop()
if not filtered:
    st.info("No profiles meet this threshold. Lower the skill coverage filter.")
    st.stop()
subset = filtered[:count]
lookup = {r["candidate_id"]: r for r in subset}


def title(key):
    return f"{key} · {lookup[key]['profile']['current_title']}"


if view == "Shortlist":
    a, b = st.columns([1.2, 1])
    with b:
        selected = st.selectbox("Inspect profile", list(lookup), format_func=title)
        evidence(lookup[selected])
    with a:
        st.markdown(f"**Showing {len(subset)} of {len(filtered)} matching profiles**")
        render_list(subset, selected)
        st.download_button(
            "Download visible shortlist", shortlist(subset), "shortlist.csv", "text/csv"
        )
elif view == "Compare profiles":
    if len(subset) < 2:
        st.info("Lower the threshold to compare two profiles.")
    else:
        a, b = st.columns(2)
        first = a.selectbox("First profile", list(lookup), format_func=title)
        second = b.selectbox(
            "Second profile", [key for key in lookup if key != first], format_func=title
        )
        with a:
            evidence(lookup[first])
        with b:
            evidence(lookup[second])
else:
    st.subheader("What changes if the rubric changes?")
    st.write(
        "Compare the current rank with a text-only ranking and a skills-only ranking across the full collection. Ties use profile ID."
    )
    positions = []
    for value in [0, 100]:
        alternative = discover(records, brief, skill_weight=value)
        positions.append({row["candidate_id"]: i for i, row in enumerate(alternative, 1)})
    st.dataframe(
        [
            {
                "Profile": key,
                "Text only": positions[0][key],
                "Current": r["rank"],
                "Skills only": positions[1][key],
            }
            for key, r in lookup.items()
        ],
        hide_index=True,
        width="stretch",
    )
st.caption(
    "Review aid only. Missing evidence is not proof of a missing skill. Scores have no validated relationship to hiring outcomes."
)
