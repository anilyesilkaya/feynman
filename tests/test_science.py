import pytest

from feynman import diagnostics
from feynman.build import build_document


def build(tmp_path, text, inline=True):
    source = tmp_path / "paper.md"
    source.write_text(text)
    return build_document(source, tmp_path / "out", inline=inline).read_text()


@pytest.mark.parametrize("inline", [True, False])
def test_plot_and_references(tmp_path, inline):
    (tmp_path / "results.csv").write_text("x,y,<z>\n1,2,3\n2,3,4")
    (tmp_path / "refs.bib").write_text(
        '@article{first,title="A < B", year=2019, url={javascript:bad}}\n'
        '@book{unused, title={Unused}}\n'
        '@book{second,title={Nested {Title}}, doi={10.1234/test}}'
    )
    with diagnostics.session(strict=True) as session:
        html = build(tmp_path, """---
bibliography: refs.bib
---
See [@second; @first] and [@second]. Literal `[@unused]`.

```{plot}
type: scatter
csv: results.csv
x: x
y: [y, "<z>"]
xscale: log
caption: "**Measurements** [@first]"
```
""", inline)
        assert not session.items
    assert 'data-x="log" data-y="linear" data-mode="scatter"' in html
    assert '<th scope="col">&lt;z&gt;</th>' in html
    assert '<strong>Measurements</strong>' in html
    assert '<td>1.0</td><td>2.0</td><td>3.0</td>' in html
    assert html.count('href="#bib-1"') == html.count('href="#bib-2"') == 2
    assert html.index('id="bib-1">Nested Title') < html.index('id="bib-2">A &lt; B')
    assert 'href="https://doi.org/10.1234/test"' in html
    assert "javascript:bad" not in html and "Unused" not in html
    assert '<code>[@unused]</code>' in html


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "bad", "1,2"])
def test_invalid_log_data(tmp_path, value):
    (tmp_path / "run.csv").write_text("x,y\n1," + value)
    with diagnostics.session() as session:
        html = build(tmp_path, "```{plot}\ncsv: run.csv\nx: x\ny: y\nyscale: log\n```")
        assert session.items
        assert "Plot unavailable" in html


def test_missing_citation_and_unsafe_paths(tmp_path):
    with diagnostics.session() as session:
        html = build(tmp_path, "---\nbibliography: ../refs.bib\n---\n[@unknown]\n\n"
                     "```{plot}\ncsv: ../run.csv\nx: a\ny: b\n```")
        assert len(session.items) == 3
        assert "?unknown" in html
