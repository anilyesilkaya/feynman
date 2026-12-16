import json
import re
from html import unescape

import pytest

from feynman import cache, diagnostics, experiments
from feynman._sweep import compile_sweep
from feynman.build import build_document
from feynman.execute import CellResult
from feynman.render import render_document

CODE = """a = slider(0, 1, step=0.5, default=0.25)
b = slider(1, 2, 1, default=2)
plot([0, 1], [0, 1], label="x < y")
point(a, b, label="Selected")
"""
BLOCK = '::: experiment {#exp-g title="A & B"}\n~~~python\n' + CODE + "~~~\n:::\n"


def test_sweep_order_default_and_deduplication():
    data = compile_sweep(CODE)
    assert data["controls"][0]["values"] == [0, 0.25, 0.5, 1]
    assert [p["initial"] for p in data["controls"]] == [1, 1]
    assert len(data["frames"]) == 8
    assert len(data["shapes"]) == 9
    assert data["shapes"][data["frames"][3][1]] == ((0.25, 2),)


@pytest.mark.parametrize(
    "code",
    [
        "point(1, 1)",
        "a=slider(2, 1)",
        "a=slider(1, 2, step=0)",
        "a=slider(0, 1, default=2)",
        "a=slider(0, 500, 1)\nb=slider(0, 10, 1)",
        "a=slider(0, 1)\npoint(a, math.nan)",
        "a=slider(0, 1)\nplot([0,1],[0])",
        "a=slider(0, 1)\npoint(0,1)\nif a: point(a,1)",
    ],
)
def test_bad_sweeps(code):
    with pytest.raises(ValueError):
        compile_sweep(code)


def test_render_inline_and_crossref(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    doc = tmp_path / "test.md"
    doc.write_text("See @exp-g.\n\n" + BLOCK, encoding="utf-8")
    html = build_document(doc, tmp_path / "out", inline=True).read_text(
        encoding="utf-8"
    )
    assert 'href="#exp-g">Figure 1' in html
    assert "Figure 1 · A &amp; B" in html and "x &lt; y" in html
    assert 'data-reading="1">(0.25, 2)' in html
    assert 'aria-valuetext="0.25"' in html and "<polyline" in html
    data = json.loads(unescape(re.search('data-experiment="([^"]+)"', html)[1]))
    x, y = data["shapes"][data["frames"][3][1]]
    assert f'cx="{x}" cy="{y}"' in html


def test_invalid_block_diagnosed_without_executing_fences():
    with diagnostics.session(strict=True) as diags:
        _, body = render_document(BLOCK.replace("~~~python", "prose\n~~~{python}"))
    assert diags.should_fail()
    assert "expected exactly one" in body


def test_cache_source_data_prose_and_bypass(tmp_path, monkeypatch):
    src = tmp_path / "post.md"
    data = tmp_path / "data"
    data.write_text("1")
    calls = []

    def run(code):
        calls.append(code)
        return compile_sweep(code)

    monkeypatch.setattr(experiments, "_run", run)

    def build(prose="", block=BLOCK):
        render_document(
            "---\ncache_inputs: [data]\n---\n" + prose + "\n\n" + block, source=str(src)
        )

    with cache.session(tmp_path / "cache"):
        build()
        build("edit")
        assert len(calls) == 1
        data.write_text("2")
        build()
        build(block=BLOCK.replace("0.25", "0.35"))
        assert len(calls) == 3
    with cache.session(None):
        build()
    assert len(calls) == 4


def test_notebook_cache_preserves_shared_state_and_skips_errors(tmp_path):
    calls = []

    def execute(sources):
        calls.append(sources)
        return [
            CellResult(i, [s], "error" if s == "bad" else None)
            for i, s in enumerate(sources)
        ]

    with cache.session(tmp_path / "cache"):
        c = cache.DocumentCache(tmp_path / "a.md", {"cache": True})
        for _ in range(2):
            assert c.cells(["a", "b"], execute)[1].html == "b"
        assert len(calls) == 1
        c.cells(["c", "b"], execute)
        for _ in range(2):
            assert c.cells(["bad"], execute)[0].error
        assert len(calls) == 4
