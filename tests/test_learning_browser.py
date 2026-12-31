"""Opt-in real-browser regression tests for the learning release."""
import os
from pathlib import Path

import pytest

from feynman.build import build_document

pytestmark = pytest.mark.skipif(
    os.environ.get("FEYNMAN_BROWSER_TESTS") != "1",
    reason="set FEYNMAN_BROWSER_TESTS=1 after installing Playwright Chromium",
)

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_learning_interactions(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    urls = {
        name: build_document(EXAMPLES / f"{name}.md", tmp_path, inline=True).as_uri()
        for name in ("binary-search", "learn-the-mean")
    }
    with pw.sync_playwright() as p:
        # Optional executable override supports restricted/headless build environments.
        executable = os.environ.get("FEYNMAN_CHROMIUM_EXECUTABLE")
        extra = ({"executable_path": executable,
                  "args": ["--no-sandbox", "--disable-dev-shm-usage", "--single-process", "--no-zygote", "--disable-gpu"]}
                 if executable else {})
        browser = p.chromium.launch(**extra)
        page = browser.new_page(viewport={"width": 1000, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(urls["binary-search"])
        walk = page.locator(".walkthrough")
        assert "Step 1" in walk.locator("output").inner_text()
        walk.locator("[data-next]").click()
        assert "Step 2" in walk.locator("output").inner_text()
        assert walk.locator(".walk-state .walk-array .active").count() == 1
        assert walk.locator("[data-line].active").count() == 1
        question = page.locator(".question").first
        question.locator("input[value='2']").check()
        question.get_by_role("button", name="Check answer").click()
        assert "Not quite" in question.locator("output").inner_text()
        question.locator("input[value='1']").check()
        question.get_by_role("button", name="Check answer").click()
        assert "Correct!" in question.locator("output").inner_text()

        page.goto(urls["learn-the-mean"])
        numeric = page.locator(".question").first
        numeric.locator("input[type=number]").fill("4.03")
        numeric.get_by_role("button", name="Check answer").click()
        assert numeric.locator("output").inner_text() == "Correct!"
        derivation = page.locator(".derivation")
        assert derivation.locator("[data-derive-step]:visible").count() == 1
        derivation.get_by_role("button", name="Reveal next step").click()
        assert derivation.locator("[data-derive-step]:visible").count() == 2
        derivation.get_by_role("button", name="Show all").click()
        assert derivation.locator("[data-derive-step]:visible").count() == 4
        derivation.get_by_role("button", name="Reset").click()
        assert derivation.locator("[data-derive-step]:visible").count() == 1
        page.goto(urls["learn-the-mean"] + "#eq-optimum")
        assert page.locator("#eq-optimum").is_visible()

        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(urls["binary-search"])
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert not errors
        nojs = browser.new_context(java_script_enabled=False)
        page = nojs.new_page()
        page.goto(urls["learn-the-mean"])
        assert page.locator(".derive-step:visible").count() == 4
        assert page.locator(".learning-answer summary").first.is_visible()
        browser.close()
