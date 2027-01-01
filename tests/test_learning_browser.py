"""Browser checks for standalone lessons and the published example collection."""
import os
from pathlib import Path

import pytest

from feynman.build import build_document
from feynman.collection import build_all

pytestmark = pytest.mark.skipif(
    os.environ.get("FEYNMAN_BROWSER_TESTS") != "1",
    reason="set FEYNMAN_BROWSER_TESTS=1 after installing Playwright Chromium",
)

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def browser():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        # Optional executable override supports restricted/headless build environments.
        executable = os.environ.get("FEYNMAN_CHROMIUM_EXECUTABLE")
        extra = ({"executable_path": executable,
                  "args": ["--no-sandbox", "--disable-dev-shm-usage", "--single-process", "--no-zygote", "--disable-gpu"]}
                 if executable else {})
        browser = p.chromium.launch(**extra)
        yield browser
        browser.close()


def test_learning_interactions(tmp_path, browser):
    urls = {
        name: build_document(EXAMPLES / f"{name}.md", tmp_path, inline=True).as_uri()
        for name in ("binary-search", "learn-the-mean")
    }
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
    nojs = browser.new_context(java_script_enabled=False, viewport={"width": 320, "height": 568})
    page = nojs.new_page()
    page.goto(urls["learn-the-mean"])
    assert page.locator(".derive-step:visible").count() == 4
    assert page.locator(".learning-answer summary").first.is_visible()
    page.set_viewport_size({"width": 915, "height": 412})
    assert page.locator("article").bounding_box()["width"] > 600


@pytest.fixture(scope="module")
def example_site(tmp_path_factory):
    site = tmp_path_factory.mktemp("examples")
    build_all(EXAMPLES, site)
    return site


ORIGIN = "https://feynman.test/"


@pytest.fixture
def phone(browser, example_site):
    page = browser.new_page(
        viewport={"width": 390, "height": 844}, has_touch=True,
        is_mobile=True, reduced_motion="reduce", color_scheme="light",
    )
    # Serve real sidecars, dynamic imports and the search index without a server.
    page.route(ORIGIN + "**", lambda route: route.fulfill(
        path=example_site / route.request.url.removeprefix(ORIGIN)
    ))
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield page
    assert not errors


def test_every_example_fits_portrait_and_landscape(phone, example_site):
    for doc in sorted(example_site.rglob("*.html")):
        phone.goto(ORIGIN + doc.relative_to(example_site).as_posix())
        for width, height in ((320, 568), (844, 390)):
            phone.set_viewport_size({"width": width, "height": height})
            assert phone.evaluate("document.documentElement.scrollWidth") <= width, doc
            assert phone.locator(".feynman-header").bounding_box()["height"] <= 64, doc
            # A missing sidebar must not leave the prose in the sidebar column.
            if phone.locator("article").count():
                assert phone.locator("article").first.bounding_box()["width"] >= width * .8, doc
            controls = phone.locator(
                "button:visible, summary:visible, .learning-option:visible, "
                "input[type=range]:visible, .header-actions a:visible"
            )
            assert controls.evaluate_all(
                "els => els.every(e => e.offsetWidth >= 44 && e.offsetHeight >= 44)"
            ), doc


def test_mobile_navigation_search_and_rotation(phone):
    phone.goto(ORIGIN + "index.html")
    phone.get_by_role("searchbox").fill("binary search")
    phone.wait_for_selector(".search-status:not(:empty)", state="attached")
    assert phone.get_by_role("searchbox").is_enabled()
    phone.locator("[data-topic]").select_option("algorithms")
    assert phone.locator(".blog-entry:visible").count() == 1
    phone.locator(".blog-entry:visible").tap()
    phone.wait_for_url("**/binary-search.html")
    phone.locator(".menu-toggle").tap()
    phone.locator(".page-menu .contents a").nth(1).tap()
    phone.wait_for_url("**/binary-search.html#follow-the-actual-algorithm")
    assert phone.locator(".page-menu").is_hidden()
    phone.locator(".menu-toggle").tap()
    phone.keyboard.press("Escape")
    assert phone.locator(".menu-toggle").get_attribute("aria-expanded") == "false"
    phone.set_viewport_size({"width": 1200, "height": 800})
    phone.wait_for_selector("#notebook .contents a")
    assert phone.locator(".menu-toggle").is_hidden()
    phone.set_viewport_size({"width": 320, "height": 568})
    phone.goto(ORIGIN + "probability/01-outcomes.html")
    phone.locator(".menu-toggle").tap()
    assert phone.locator(".pager-next").bounding_box()["width"] > 260
    phone.locator(".chapter-next").tap()
    phone.wait_for_url("**/02-repeated-trials.html")
    assert phone.locator(".pager-prev").bounding_box()["width"] > 260


def test_touch_controls(phone):
    phone.goto(ORIGIN + "binary-search.html")
    walk = phone.locator(".walkthrough")
    assert walk.locator("input").bounding_box()["width"] > 300
    for _ in range(3):
        walk.locator("[data-next]").tap()
    assert walk.locator(".walk-state li.active span").inner_text() == "15"
    assert walk.locator(".walk-code").evaluate("el => el.scrollWidth <= el.clientWidth")
    phone.goto(ORIGIN + "learn-the-mean.html")
    phone.locator(".exp-controls input").tap()
    assert phone.locator(".exp-controls output").inner_text() == "4.5"
    # A browser may move the range before cancelling the gesture for a scroll.
    slider = phone.locator(".exp-controls input")
    slider.dispatch_event("pointerdown", {"pointerType": "touch", "isPrimary": True})
    slider.fill("2")
    slider.dispatch_event("pointercancel", {"pointerType": "touch", "isPrimary": True})
    assert phone.locator(".exp-controls output").inner_text() == "4.5"
    phone.locator(".exp-controls button").tap()
    assert phone.locator(".exp-controls output").inner_text() == "1"
    phone.locator("[data-reveal]").tap()
    assert phone.locator(".derive-step:visible").count() == 2
    phone.goto(ORIGIN + "visualisation-gallery.html")
    sticky = phone.locator(".fv-sticky")
    assert sticky.bounding_box()["height"] < 844 * .65
    wave = phone.locator("#viz-wave")
    wave.get_by_role("button", name="play").tap()
    wave.get_by_role("button", name="Next step").tap()
    assert wave.get_by_role("button", name="play").is_visible()
    wave.locator("input").tap()
    assert wave.locator("input").input_value() == "12"


def test_touch_plot_inspect_zoom_and_pan(phone):
    phone.goto(ORIGIN + "scientific-report.html")
    plot = phone.locator(".science-plot")
    chart = plot.locator("svg")
    phone.locator(".feynman-theme-toggle").tap()
    assert phone.locator("html").get_attribute("data-theme") == "dark"
    chart.locator("g circle").nth(2).tap()
    assert "Samples = 50 · Baseline = 0.42" in plot.locator("output").inner_text()
    line = chart.locator("polyline").first
    original = line.get_attribute("points")
    plot.get_by_role("button", name="Zoom in").tap()
    assert line.get_attribute("points") != original
    assert chart.evaluate("el => getComputedStyle(el).touchAction") == "auto"
    plot.get_by_role("button", name="Pan", exact=True).tap()
    assert chart.evaluate("el => getComputedStyle(el).touchAction") == "pinch-zoom"
    plot.get_by_role("button", name="Reset").tap()
    assert line.get_attribute("points") == original
    assert chart.evaluate("el => getComputedStyle(el).touchAction") == "auto"
    plot.locator("summary").tap()
    assert plot.locator("table").is_visible()
