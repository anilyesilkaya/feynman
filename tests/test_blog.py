from xml.etree import ElementTree as ET

import pytest

from feynman import diagnostics
from feynman.collection import build_all


CONFIG = """blog: true
title: Signals & Noise
tagline: An engineer's notebook
base_url: https://example.org/notes/
author: A & B
bio: More about us.
"""


@pytest.fixture
def site(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    config = src / "feynman.yml"
    config.write_text(CONFIG)
    (src / "first post.md").write_text(
        "---\ntitle: First & foremost\ntags: [math, ML]\nseries: Basics\n"
        "featured: true\ndate: 2026-07-01\nimage: graph.png\n---\n" + "words " * 201
    )
    (src / "graph.png").write_bytes(b"image")
    (src / "second.md").write_text(
        "---\ntitle: Second\ntags: [ML]\nseries: Basics\ndate: 2026-08-01\n---\nRead on."
    )
    (src / "draft.md").write_text("---\ndraft: true\ntitle: Unpublished\n---")
    (src / "book").mkdir()
    (src / "book/one.md").write_text("---\ntitle: Chapter one\n---\nHere.")
    out = tmp_path / "out"
    build_all(src, out)
    return src, out


def test_blog_navigation_and_series(site):
    _, out = site
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "Signals &amp; Noise" in index and "Featured" in index
    assert "Basics" in index and "data-topic" in index and "Unpublished" not in index
    assert "More about us." in (out / "author.html").read_text(encoding="utf-8")
    first = (out / "first post.html").read_text(encoding="utf-8")
    assert "2 min read" in first and 'href="second.html"' in first
    assert "Unpublished" not in first
    assert 'property="og:image" content="https://example.org/notes/media/' in first
    assert 'href="https://example.org/notes/first%20post.html"' in first
    chapter = (out / "book/one.html").read_text(encoding="utf-8")
    assert 'href="../feed.xml"' in chapter and 'href="../author.html"' in chapter
    assert 'href="https://example.org/notes/book/one.html"' in chapter


def test_xml_uses_only_public_urls(site):
    _, out = site
    channel = ET.parse(out / "feed.xml").find("channel")
    assert channel.findtext("title") == "Signals & Noise"
    assert channel.findtext("item/link") == "https://example.org/notes/second.html"
    assert channel.findtext("item/pubDate") == "Sat, 01 Aug 2026 00:00:00 GMT"
    urls = {loc.text for loc in ET.parse(out / "sitemap.xml").findall(".//{*}loc")}
    assert urls == {
        "https://example.org/notes/" + path
        for path in (
            "",
            "first%20post.html",
            "second.html",
            "author.html",
            "book/contents.html",
            "book/one.html",
        )
    }


def test_blog_is_opt_in_and_prunes_old_outputs(site):
    src, out = site
    (src / "feynman.yml").write_text("blog: true\n")
    build_all(src, out)
    for name in ["author.html", "feed.xml", "sitemap.xml"]:
        assert not (out / name).exists()
    assert 'href="feed.xml"' not in (out / "index.html").read_text(encoding="utf-8")
    (src / "feynman.yml").unlink()
    build_all(src, out)
    assert not (out / "theme-blog.css").exists()
    assert "data-topic" not in (out / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "config", ["blog: [", "blog: true\nbase_url: /notes", "blog: maybe"]
)
def test_invalid_site_fails_strict(site, config):
    src, out = site
    (src / "feynman.yml").write_text(config)
    old = (out / "index.html").read_bytes()
    with diagnostics.session(strict=True) as diags:
        build_all(src, out)
    assert diags.should_fail()
    assert (out / "index.html").read_bytes() == old
