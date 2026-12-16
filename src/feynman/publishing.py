"""Drafts, strict site validation and optional publication to a Pages branch."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

from feynman import diagnostics, manifest
from feynman.collection import build_all


def default_source():
    for folder in (Path("."), Path("posts"), Path("examples")):
        if (folder / "feynman.yml").is_file():
            return folder
    return Path("posts")


def new_post(title: str, directory: Path) -> Path:
    title = title.strip()
    slug = unicodedata.normalize("NFKD", title.casefold())
    slug = "".join(c for c in slug if not unicodedata.combining(c))
    slug = re.sub(r"[\W_]+", "-", slug).strip("-")
    if not slug or slug in {"index", "contents", "search-index", "author"}:
        raise ValueError("choose a title that produces a nonempty, unreserved filename")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{slug}.md"
    new_blog = not any(directory.iterdir())
    meta = {"title": title, "date": date.today(), "draft": True, "tags": []}
    with path.open("x", encoding="utf-8") as f:
        f.write("---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False))
        f.write("# series: First principles\n# featured: true\n---\n\n")
        f.write(
            "## The question\n\n## A small example\n\n## Derivation\n\n## Implementation\n"
        )
    if new_blog:
        (directory / "feynman.yml").write_text(
            "blog: true\ntitle: Field notes\n# author: Your name\n"
            "# base_url: https://username.github.io/repository\n",
            encoding="utf-8",
        )
    return path


class _Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.links = []
        self.ids = set()
        self.feed(page.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])


def _check_links(stage):
    pages = {p.resolve(): _Links(p) for p in stage.rglob("*.html")}
    for page, info in pages.items():
        for href in info.links:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc or parts.path.startswith("/"):
                continue  # only relative links are portable across Pages subpaths
            path = unquote(parts.path)
            dest = (page.parent / path).resolve() if path else page
            if path.endswith("/"):
                dest /= "index.html"
            if not dest.is_relative_to(stage.resolve()) or not dest.is_file():
                diagnostics.warn(
                    f"broken local link: {href}", source=page.relative_to(stage)
                )
            elif (
                dest in pages
                and parts.fragment
                and unquote(parts.fragment) not in pages[dest].ids
            ):
                diagnostics.warn(
                    f"missing anchor: {href}", source=page.relative_to(stage)
                )


def install(stage: Path, out: Path):
    """Only replace generated files. Reconcile a deleted book as well as posts."""
    out.mkdir(parents=True, exist_ok=True)
    owned = []
    for src in stage.rglob("*"):
        if not src.is_file() or src.name == manifest.MANIFEST_NAME:
            continue
        dest = out / src.relative_to(stage)
        if not dest.resolve().is_relative_to(out.resolve()) or dest.is_symlink():
            raise ValueError(f"unsafe output path: {dest}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        owned.append(dest)
    manifest.reconcile(out, "publish", owned)


def _git(cwd, *args):
    return subprocess.run(
        ["git", *args], cwd=cwd, text=True, stdout=subprocess.PIPE, check=True
    ).stdout.strip()


def _push(stage: Path):
    """Publish only the staged site, without switching the user's working tree."""
    remote = _git(".", "remote", "get-url", "--push", "origin")
    if Path(remote).exists():
        remote = str(Path(remote).resolve())
    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp)
        _git(repo, "init", "-q", "-b", "gh-pages")
        _git(repo, "remote", "add", "origin", remote)
        if _git(repo, "ls-remote", "--heads", "origin", "refs/heads/gh-pages"):
            _git(repo, "fetch", "-q", "--depth=1", "origin", "gh-pages")
            _git(repo, "checkout", "-q", "-B", "gh-pages", "FETCH_HEAD")
            if "publish" not in manifest._load(repo):
                raise ValueError("origin/gh-pages is not managed by feynman publish")
            if any(p.is_symlink() for p in repo.rglob("*")):
                raise ValueError("unexpected symbolic link in the Pages branch")
        install(stage, repo)
        _git(repo, "add", "--all", "--force", ".")
        if _git(repo, "status", "--porcelain"):
            name = _git(".", "config", "user.name")
            email = _git(".", "config", "user.email")
            _git(
                repo,
                "-c",
                f"user.name={name}",
                "-c",
                f"user.email={email}",
                "commit",
                "-qm",
                "Publish Feynman site",
            )
            _git(repo, "push", "origin", "HEAD:refs/heads/gh-pages")


def verify(source: Path, out: Path | None = None, *, drafts=False, push=False):
    if out is not None and (drafts or source.resolve().is_relative_to(out.resolve())):
        raise ValueError(
            "publish requires a separate output folder and excludes drafts"
        )
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        with diagnostics.session(strict=True) as checks:
            result = build_all(source, stage, include_drafts=drafts)
            if not checks.should_fail():
                if not result.pages and not result.books:
                    diagnostics.warn(
                        "no articles to publish. Check draft flags", source=source
                    )
                else:
                    _check_links(stage)
        if checks.should_fail():
            return 1
        if out is not None:
            (stage / ".nojekyll").touch()
            install(stage, out)
            print(f"Pages files ready in {out}")
            if push:
                _push(stage)
                print("Published to origin/gh-pages")
        else:
            print(
                f"Checked {len(result.pages)} post(s) and {len(result.books)} book(s)"
            )
        return 0
