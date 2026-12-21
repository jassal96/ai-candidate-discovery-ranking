"""Run against a local app after starting Streamlit. Use synthetic examples only."""

import argparse
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(page, url, shots):
    page.set_default_timeout(12000)
    page.goto(url)
    expect(page.locator(".entry.active")).to_contain_text("P-001")
    expect(page.locator(".total")).to_contain_text("72.02")

    def choose(i, option):
        page.get_by_role("combobox").nth(i).click()
        page.get_by_role("option", name=option, exact=True).click()

    choose(2, "5")
    expect(page.locator(".entry:not(.labels)")).to_have_count(5)
    choose(3, "P-009 · Information retrieval researcher")
    expect(page.locator(".evidence")).to_contain_text("58.23")
    expect(page.locator(".no")).to_contain_text("Embeddings")
    page.mouse.move(10, 10)
    page.wait_for_timeout(600)
    if shots:
        page.screenshot(path="docs/shortlist.png")
    with page.expect_download() as export:
        page.get_by_text("Download visible shortlist", exact=True).click()
    contents = Path(export.value.path()).read_text()
    assert len(contents.splitlines()) == 6 and "P-001" in contents and "summary" not in contents
    page.get_by_text("Compare profiles", exact=True).click()
    expect(page.locator(".evidence")).to_have_count(2)
    page.mouse.move(10, 10)
    page.wait_for_timeout(500)
    if shots:
        page.screenshot(path="docs/compare.png")
    page.get_by_text("Rank sensitivity", exact=True).click()
    expect(page.get_by_text("What changes if the rubric changes?", exact=True)).to_be_visible()
    page.get_by_text("Shortlist", exact=True).click()
    choose(0, "Data engineer")
    expect(page.locator(".entry").nth(1)).to_contain_text("P-006")
    choose(1, "At least 100%")
    expect(page.locator(".entry:not(.labels)")).to_have_count(1)
    choose(0, "Custom brief")
    page.get_by_label("Job description", exact=True).fill("Python APIs")
    page.get_by_label("Job description", exact=True).press("Tab")
    field = page.get_by_label("Required skills, separated by commas", exact=True)
    field.fill("Python, Rust")
    field.press("Enter")
    expect(page.get_by_text("No profiles meet", exact=False)).to_be_visible()
    choose(1, "Any coverage")
    expect(page.locator(".entry.active")).to_be_visible()
    page.locator('input[type="file"]').set_input_files(
        {"name": "sample.json", "mimeType": "application/json", "buffer": b"[]"}
    )
    expect(page.get_by_text("Expected a nonempty array", exact=False)).to_be_visible()
    page.locator('input[type="file"]').set_input_files("examples/candidates.json")
    expect(page.locator(".entry.active")).to_be_visible()
    expect(page.locator(".brand")).to_contain_text("Local upload")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8501, type=int)
    parser.add_argument("--screenshots", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        desktop = browser.new_page(viewport={"width": 1440, "height": 1024})
        check(desktop, url, args.screenshots)
        phone = browser.new_page(viewport={"width": 390, "height": 844})
        phone.goto(url)
        expect(phone.locator(".entry.active")).to_be_visible(timeout=15000)
        expect(phone.locator(".evidence")).to_be_visible()
        assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        phone.get_by_text("Compare profiles", exact=True).click()
        expect(phone.locator(".evidence")).to_have_count(2)
        browser.close()
        print("Desktop and mobile browser checks passed.")


if __name__ == "__main__":
    main()
