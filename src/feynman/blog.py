"""Opt-in publication metadata, related reading, RSS 2.0 and sitemap output."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote, urlsplit
from xml.etree import ElementTree as ET

import yaml

from feynman import diagnostics
from feynman.parse import meta_text


@dataclass(frozen=True)
class Blog:
    title: str
    tagline: str
    base_url: str
    author: str
    bio: str
    image: str

    def url(self, relative):
        if not self.base_url:
            return ""
        return self.base_url + "/" + quote(relative)

    def page(self, path, *, image="", minutes=0, related=(), series=""):
        return {
            "site": self,
            "root": "../" * path.count("/"),
            "canonical": self.url(path if path != "index.html" else ""),
            "social_image": image or self.image,
            "minutes": minutes,
            "related": related,
            "series": series,
        }


def load(folder: Path, title: str, tagline: str) -> Blog | None:
    path = folder / "feynman.yml"
    if not path.is_file():
        return None
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise TypeError("expected a YAML mapping")
        if config.get("blog") is not True:
            if "blog" in config and config["blog"] is not False:
                raise ValueError("blog must be true or false")
            return None
        base = meta_text(config.get("base_url")).rstrip("/")
        image = meta_text(config.get("image"))
        for key, value in (("base_url", base), ("image", image)):
            if not value:
                continue
            u = urlsplit(value)
            if (
                u.scheme not in ("https", "http")
                or not u.hostname
                or u.username
                or any(c.isspace() for c in value)
                or (key == "base_url" and (u.query or u.fragment))
            ):
                raise ValueError(f"{key} must be an absolute HTTP(S) URL")
    except (yaml.YAMLError, TypeError, ValueError) as exc:
        diagnostics.warn(f"invalid site configuration: {exc}", source=path)
        return None
    return Blog(
        title=title or meta_text(config.get("title")) or folder.resolve().name,
        tagline=tagline
        or meta_text(config.get("tagline"))
        or "Ideas, made understandable.",
        base_url=base,
        author=meta_text(config.get("author")),
        bio=meta_text(config.get("bio")),
        image=image,
    )


def related_posts(post, posts):
    tags = set(post.tags)

    def score(other):
        return bool(post.series and post.series == other.series), len(
            tags.intersection(other.tags)
        )

    candidates = (p for p in posts if p is not post and any(score(p)))
    return sorted(candidates, key=lambda p: (*score(p), p.date), reverse=True)[:3]


def series_groups(posts):
    groups = {}
    for post in posts:
        if post.series:
            groups.setdefault(post.series, []).append(post)
    # Dated articles form an oldest-first reading path. Books have their own TOC.
    for group in groups.values():
        group.sort(key=lambda p: (not p.date, p.date))
    return groups


def write_xml(out_dir, site, posts, chapter_paths):
    """Build URLs from published records only, never by crawling stale output."""
    if not site.base_url:
        return []
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = site.title
    ET.SubElement(channel, "link").text = site.url("")
    ET.SubElement(channel, "description").text = site.tagline
    for post in posts:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = post.title
        ET.SubElement(item, "link").text = site.url(post.url)
        ET.SubElement(item, "guid").text = site.url(post.url)
        ET.SubElement(item, "description").text = post.subtitle or post.text[:250]
        for tag in post.tags:
            ET.SubElement(item, "category").text = tag
        try:
            day = date.fromisoformat(post.date)
        except ValueError:
            continue  # Dates in prose are valid on cards but not RSS pubDates.
        dt = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
        ET.SubElement(item, "pubDate").text = format_datetime(dt, usegmt=True)

    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    paths = [""] + (["author.html"] if site.author else [])
    for path in paths + [p.url for p in posts] + chapter_paths:
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = site.url(path)
    files = []
    for tree, name in ((rss, "feed.xml"), (sitemap, "sitemap.xml")):
        ET.indent(tree)
        ET.ElementTree(tree).write(
            out_dir / name, encoding="utf-8", xml_declaration=True
        )
        files.append(out_dir / name)
    return files
