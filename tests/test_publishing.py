import shutil
import subprocess
from pathlib import Path

import pytest

from feynman import cli, preview
from feynman.parse import split_front_matter


def test_new_and_preview_draft(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    title = "Entropy: Is 'more' always better?"
    assert cli.main(["new", title]) == 0
    src = Path("posts")
    draft = src / "entropy-is-more-always-better.md"
    before = draft.read_text(encoding="utf-8")
    meta = split_front_matter(before).meta
    assert meta["title"] == title and meta["draft"] is True
    assert cli.main(["new", title]) == 2
    assert draft.read_text(encoding="utf-8") == before
    assert cli.main(["new", "///"]) == 2
    assert cli.main(["new", "Index"]) == 2
    assert cli.main(["check", "--drafts"]) == 0
    assert not Path("_site").exists()
    assert cli.main(["publish"]) == 1
    out = tmp_path / "preview"
    preview._rebuild(src, out)
    assert (out / draft.with_suffix(".html").name).exists()
    assert "__revision" in (out / "index.html").read_text(encoding="utf-8")


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    src = Path("posts")
    src.mkdir()
    (src / "a.md").write_text("---\ntitle: First\n---\n\n[Next](b.html#section)")
    (src / "b.md").write_text("---\ntitle: Second\n---\n\n## Section")
    (src / "secret.md").write_text("---\ntitle: Secret\ndraft: true\n---\n@fig-missing")
    return src


def test_publish_excludes_drafts_and_checks_before_writing(project):
    assert cli.main(["check"]) == 0
    assert cli.main(["check", "--drafts"]) == 1
    assert cli.main(["publish"]) == 0
    out = Path("_site")
    assert (out / ".nojekyll").exists()
    assert not (out / "secret.html").exists()
    original = (out / "a.html").read_bytes()
    assert b"__revision" not in original
    for link in ["b.html#missing", "missing.html", "secret.html", "../posts/a.md"]:
        (project / "a.md").write_text(f"[link]({link})")
        assert cli.main(["publish"]) == 1
        assert (out / "a.html").read_bytes() == original
    (project / "a.md").write_text("[external](https://example.org)")
    (project / "b.md").unlink()
    (out / "CNAME").write_text("example.org")
    assert cli.main(["publish"]) == 0
    assert not (out / "b.html").exists()
    assert (out / "CNAME").read_text() == "example.org"


def test_publish_book_only_and_preview_chapters(project):
    book = project / "book"
    book.mkdir()
    for path in project.glob("*.md"):
        path.rename(book / path.name)
    (book / "a.md").write_text("A chapter")
    (book / "secret.md").write_text("---\ndraft: true\n---\nA draft.")
    assert cli.main(["publish"]) == 0
    assert Path("_site/book/a.html").is_file()
    assert not Path("_site/book/secret.html").exists()
    preview._rebuild(project, Path("preview"))
    assert Path("preview/book/secret.html").is_file()


def test_cache_flags(project, tmp_path):
    (project / "a.md").write_text(
        "::: experiment\n~~~python\nx=slider(0,1)\npoint(x,x)\n~~~\n:::\n"
    )
    assert cli.main(["check", "--no-cache"]) == 0
    assert not (tmp_path / ".feynman-cache").exists()
    assert cli.main(["publish", "--cache-dir", "custom-cache"]) == 0
    assert len(list(Path("custom-cache").glob("*.json"))) == 1


@pytest.mark.skipif(not shutil.which("git"), reason="Git is optional")
def test_push_to_disposable_local_origin_only(project, tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    remote = tmp_path / "origin.git"
    git("init", "-q", "--bare", str(remote))
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", str(remote))
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.org")
    Path("private.txt").write_text("never publish")
    git("add", "private.txt")
    before = git("status", "--porcelain", "--untracked-files=no")
    assert cli.main(["publish", "--push"]) == 0
    (project / "a.md").write_text("Changed")
    (project / "b.md").unlink()
    assert cli.main(["publish", "--push"]) == 0
    assert git("branch", "--show-current") == "main"
    assert git("status", "--porcelain", "--untracked-files=no") == before
    tree = git(
        "--git-dir", str(remote), "ls-tree", "-r", "--name-only", "gh-pages"
    ).splitlines()
    assert {"a.html", "index.html", ".nojekyll"}.issubset(tree)
    assert not {"private.txt", "b.html", "secret.html"}.intersection(tree)
    assert git("--git-dir", str(remote), "rev-list", "--count", "gh-pages") == "2"
