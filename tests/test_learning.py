"""Learning directives, strict diagnostics, static fallback and real snapshots."""
from __future__ import annotations

import json
import re
from html import unescape

import pytest

from feynman import cli, diagnostics
from feynman._walkthrough import compile_trace
from feynman.build import build_document
from feynman.render import render_document

TRACE = """a = [1, 2]
record(variables={"a": a}, array=a, active=[0], note="<first>")
a[0] = 9
record(variables={"a": a}, array=a, active=[1])
"""
WALK = '::: walkthrough {#walk-demo title="A & B"}\n~~~python\n' + TRACE + "~~~\n:::\n"
QUESTION = """:::: question {#q-choice type=multiple-choice}
Choose **one**.

- [ ] $x=2$
- [x] $x=0$

::: hint
Think about @eq-value.
:::
::: explanation
Zero.
:::
::::
"""
DERIVATION = """:::: derivation {#der-demo}
::: derive-step {title="First"}
$$x^2$$ (eq-value)
:::
::: derive-step {title="Second"}
$$x=0$$
:::
::::
"""


def test_trace_snapshot_and_line():
    frames = compile_trace(TRACE)
    assert frames[0] == {"line": 1, "variables": {"a": [1, 2]}, "array": [1, 2],
                         "active": [0], "note": "<first>"}
    assert frames[1]["variables"]["a"] == [9, 2]
    assert frames[1]["line"] == 3


@pytest.mark.parametrize("source", [
    "x=1", "record(line=99)", "record(array=[1], active=[2])",
    "record(variables={'x': float('nan')})", "record(variables={'x': object()})",
    "for i in range(257): record(line=1)", "record(array=list(range(65)))",
    "record(note='a'*17000)", "record(note=1)",
])
def test_trace_limits(source):
    with pytest.raises(ValueError):
        compile_trace(source)


def test_full_learning_build(tmp_path):
    doc = tmp_path / "article.md"
    doc.write_text("See @walk-demo, @q-choice and @der-demo.\n\n" + WALK + "\n" +
                   QUESTION + "\n" + DERIVATION, encoding="utf-8")
    with diagnostics.session(strict=True) as diag:
        page = build_document(doc, tmp_path / "out", inline=True)
    assert not diag.items
    html = page.read_text()
    assert 'href="#walk-demo">Walkthrough 1' in html
    assert 'href="#q-choice">Exercise 1' in html
    assert 'href="#der-demo">Derivation 1' in html
    assert 'href="#eq-value">Equation 1' in html
    frames = json.loads(unescape(re.search(r'data-walkthrough="([^"]+)"', html)[1]))
    assert frames == compile_trace(TRACE)
    assert "&lt;first&gt;" in html and "A &amp; B" in html
    assert "All 2 recorded steps" in html
    assert 'data-check="{&quot;correct&quot;:2}"' in html
    assert 'class="learning-answer"' in html and "Option 2" in html
    assert html.count('class="derive-step" data-derive-step') == 2
    assert '<math' in html and 'class="learning-hint"' in html


@pytest.mark.parametrize("bad, expected", [
    (WALK.replace("~~~python", "~~~text"), "exactly one fenced Python"),
    (WALK.replace(TRACE, "record(line=99)\n"), "record line"),
    (QUESTION.replace("- [x] $x=0$", "- [ ] $x=0$"), "exactly one [x]"),
    (QUESTION.replace("- [ ] $x=2$", "- [x] $x=2$"), "exactly one [x]"),
    (QUESTION.replace("type=multiple-choice", "type=numeric answer=nan"), "finite answer"),
    (QUESTION.replace("type=multiple-choice", "type=unknown"), "unknown question type"),
    (QUESTION.replace("::: explanation", "::: hint"), "exactly one nested"),
    (DERIVATION.replace("::: derive-step {title=\"Second\"}", "::: box"), "at least two"),
    ("::: hint\nOrphan\n:::\n", "must be nested directly"),
    (WALK.replace("title=", "typo="), "unknown walkthrough option"),
])
def test_invalid_learning_diagnostic(bad, expected):
    source = "---\ntitle: Bad\n---\n\n" + bad
    with diagnostics.session(strict=True) as diag:
        render_document(source, source="bad.md")
    assert diag.should_fail()
    item = next(d for d in diag.items if expected in d.message)
    assert item.source == "bad.md"
    assert item.line is not None and item.line >= 5


def test_numeric_and_self_assessment():
    body = """:::: question {type=numeric answer=1.5 tolerance=0.01}
Calculate.

::: explanation
Answer.
:::
::::

:::: question {type=programming}
Implement.

::: explanation
~~~python
print(1)
~~~
:::
::::
"""
    with diagnostics.session(strict=True) as diag:
        _, result = render_document(body)
    assert not diag.items
    assert "1.5 (± 0.01)" in result
    assert 'type="number" step="any"' in result
    assert "<textarea" in result and "Your code" in result


def test_strict_failure_not_published(tmp_path):
    src = tmp_path / "wrong.md"
    src.write_text(WALK.replace(TRACE, "record(line=99)\n"))
    out = tmp_path / "site"
    assert cli.main(["build", str(src), "-o", str(out), "--strict"]) == 1
    assert not (out / "wrong.html").exists()


def test_doctor(tmp_path, capsys):
    assert cli.main(["doctor", str(tmp_path)]) == 0
    assert "Ready." in capsys.readouterr().out
    (tmp_path / "feynman.yml").write_text("blog: invalid")
    assert cli.main(["doctor", str(tmp_path)]) == 1
