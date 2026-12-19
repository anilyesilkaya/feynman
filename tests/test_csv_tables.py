"""CSV data is literal. The surrounding table uses normal Feynman markup."""

import pytest

from feynman import diagnostics
from feynman.build import build_document


@pytest.mark.parametrize("inline", [True, False])
def test_csv_table(tmp_path, inline):
    source = tmp_path / "report.md"
    source.write_text(
        'See @tbl-run and @tbl-next.\n\n'
        '{.sortable .striped .compact #tbl-run caption="**Trial** one"}\n'
        ':::csv raw data.csv\n\n'
        '{#tbl-next}\n|x|\n|---|\n|1|\n'
    )
    data = tmp_path / "raw data.csv"
    data.write_bytes(
        b'\xef\xbb\xbfRun,<tag>,Rate\r\n001,"a,b",1.20e-4\r\n\r\n'
        b'002,"line one\n<script>@fig-fake</script>",\r\n'
    )
    with diagnostics.session(strict=True) as session:
        page = build_document(source, tmp_path / "out", inline=inline)
        assert not session.items
    html = page.read_text()
    assert 'href="#tbl-run">Table 1</a>' in html
    assert 'href="#tbl-next">Table 2</a>' in html
    assert '<strong>Trial</strong> one' in html
    assert 'feynman-table-sortable feynman-table-striped feynman-table-compact' in html
    assert '<th scope="col">&lt;tag&gt;</th>' in html
    assert '<td>001</td><td>a,b</td><td>1.20e-4</td>' in html
    assert 'line one\n&lt;script&gt;@fig-fake&lt;/script&gt;</td><td></td>' in html
    assert not list(page.parent.rglob("*.csv"))
    data.write_text("Run,Rate\n003,0.1\n")
    build_document(source, page.parent, inline=inline)
    assert "<td>003</td>" in page.read_text()
    assert "<td>001</td>" not in page.read_text()


@pytest.mark.parametrize("data", [
    None, b"", b"X,Y\n", b"X,\n1,2", b"X,Y\n1", b'X\n"bad', b"X\n\xff",
])
def test_bad_data_warns_and_strict_preserves_previous_page(tmp_path, data):
    source = tmp_path / "report.md"
    source.write_text(":::csv run.csv\n")
    if data is not None:
        (tmp_path / "run.csv").write_bytes(data)
    page = build_document(source, tmp_path / "out", inline=True)
    assert "CSV data unavailable" in page.read_text()
    page.write_text("previous")
    with diagnostics.session(strict=True) as session:
        build_document(source, page.parent, inline=True)
        assert session.should_fail()
        assert "run.csv" in session.items[0].message
    assert page.read_text() == "previous"


def test_paths_and_code_examples(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    outside = tmp_path / "outside.csv"
    outside.write_text("X\nprivate-value\n")
    (docs / "link.csv").symlink_to(outside)
    source = docs / "report.md"
    source.write_text(
        ":::csv ../outside.csv\n:::csv link.csv\n:::csv https://example.org/x.csv\n"
        "\n```md\n:::csv example.csv\n```\n"
    )
    with diagnostics.session() as session:
        html = build_document(source, tmp_path / "out", inline=True).read_text()
        assert len(session.items) == 3
    assert "private-value" not in html
    assert html.count("CSV data unavailable") == 3


@pytest.mark.parametrize("before, after, expected", [
    ("", "---", "<hr"),
    ("", ": explanation", ": explanation"),
    ("| Header |\n| --- |\n| previous |\n", "", "<td>previous</td>"),
    ("> quoted\n", "", "<blockquote>"),
])
def test_csv_is_a_standalone_block(tmp_path, before, after, expected):
    (tmp_path / "results.csv").write_text("Value\n1234\n")
    source = tmp_path / "report.md"
    source.write_text(f"{before}:::csv results.csv\n{after}\n")
    html = build_document(source, tmp_path / "out").read_text()
    assert html.count("<td>1234</td>") == 1
    assert ":::csv results.csv" not in html
    assert expected in html
    if before.startswith(">"):
        assert html.index("<td>1234</td>") > html.index("</blockquote>")


def test_csv_label_before_horizontal_rule(tmp_path):
    (tmp_path / "results.csv").write_text("Value\n1234\n")
    source = tmp_path / "report.md"
    source.write_text("See @tbl-data.\n\n{#tbl-data .sortable}\n:::csv results.csv\n---\n")
    with diagnostics.session(strict=True) as session:
        page = build_document(source, tmp_path / "out")
        assert not session.items
    html = page.read_text()
    assert 'href="#tbl-data">Table 1</a>' in html
    assert 'class="feynman-table feynman-table-sortable"' in html
    assert "<hr" in html
