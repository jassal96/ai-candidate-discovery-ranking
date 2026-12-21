"""Dashboard views share the CLI's validated discovery pipeline."""

import json
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent


def example(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8"))


def badges(names, kind="yes"):
    return "".join(f'<span class="chip {kind}">{escape(name)}</span>' for name in names)


def render_list(rows, selected):
    html = '<div class="list"><div class="entry labels"><div>#</div><div>Profile</div><div>Skills</div><div>Points</div></div>'
    for r in rows:
        key = r["candidate_id"]
        role = escape(r["profile"]["current_title"])
        n = len(r["matched"])
        total = n + len(r["missing"])
        css = "active" if key == selected else ""
        html += f"""<div class="entry {css}">
        <div class="order">{r["rank"]:02d}</div><div class="role">{role}<small>{escape(key)}</small></div>
        <div>{n} / {total}</div><div class="score">{r["final_score"]:.2f}</div></div>"""
    st.html(html + "</div>")


def evidence(row):
    title = escape(row["profile"]["current_title"])
    text = escape(row["profile"]["summary"])
    bars = ""
    for signal, points in row["points"].items():
        bars += f"""<div class="bar"><b>{signal}</b><div class="rail"><div style="width:{points}%"></div></div><b>{points:.2f}</b></div>"""
    gap = badges(row["missing"], "no") or "All required skills are listed."
    st.html(f"""<section class="evidence">
        <div class="kicker">PROFILE {escape(row["candidate_id"])} &nbsp; / &nbsp; RANK {row["rank"]:02d}</div>
        <h3>{title}</h3><p>{text}</p>
        <div class="kicker">MATCHED SKILLS</div><div class="tags">{badges(row["matched"]) or "No exact matches"}</div>
        <div class="kicker">NOT LISTED</div><div class="tags">{gap}</div>
        <div class="total"><strong>Score breakdown</strong><strong>{row["final_score"]:.2f} / 100</strong></div>{bars}
        </section>""")
