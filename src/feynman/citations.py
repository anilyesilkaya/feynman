"""Document-local numeric citations and a small, literal BibTeX reader."""

import re
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

from feynman import diagnostics


def citation_rule(state, silent):
    if state.linkLevel or not state.src.startswith("[@", state.pos):
        return False
    match = re.compile(r"\[@([\w.:+/-]+(?:\s*;\s*@[\w.:+/-]+)*)\](?![\[(])").match(
        state.src, state.pos
    )
    if not match:
        return False
    if not silent:
        state.push("citation", "", 0).content = match[1]
    state.pos = match.end()
    return True


def _value(text, start):
    """Consume one field, preserving escaped characters and nested braces."""
    if text[start] not in '{"':
        match = re.compile(r"[^,\s})#]+").match(text, start)
        if not match:
            raise ValueError("expected a field value")
        return match[0], match.end()
    quoted = text[start] == '"'
    depth = 0
    i = start + 1
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if not depth and ch == ('"' if quoted else '}'):
            return " ".join(text[start+1:i].replace("{", "").replace("}", "").split()), i+1
        depth += (ch == "{") - (ch == "}")
        i += 1
    raise ValueError("unterminated field")


def entries(text):
    text = re.sub(r"(?m)^\s*%.*$", "", text)
    header = re.compile(r"@\w+\s*([{(])\s*([^\s,]+)\s*,\s*")
    field = re.compile(r"(\w[\w-]*)\s*=\s*")
    i = 0
    while match := header.search(text, i):
        end = "}" if match[1] == "{" else ")"
        key, i = match[2], match.end()
        fields = {}
        while i < len(text) and text[i] != end:
            name = field.match(text, i)
            if not name or name.end() >= len(text):
                raise ValueError(f"invalid field in {key}")
            value, i = _value(text, name.end())
            fields[name[1].lower()] = value
            i = re.compile(r"\s*").match(text, i).end()
            if text[i:i+1] == ",":
                i = re.compile(r"\s*").match(text, i+1).end()
            elif text[i:i+1] != end:
                raise ValueError(f"expected comma in {key}")
        if i >= len(text):
            raise ValueError(f"unterminated entry {key}")
        yield key, fields
        i += 1


def reference(fields):
    parts = [fields.get("author", "").replace(" and ", ", "), fields.get("title"),
             fields.get("journal") or fields.get("booktitle") or fields.get("publisher"),
             fields.get("year")]
    result = ". ".join(escape(p.rstrip(".")) for p in parts if p) + "."
    doi = fields.get("doi")
    url = "https://doi.org/" + quote(doi, safe="/:") if doi else fields.get("url", "")
    if url.lower().startswith(("https://", "http://")) and urlsplit(url).hostname:
        result += f' <a href="{escape(url)}">{escape(doi or url)}</a>'
    return result


class Bibliography:
    def __init__(self, root, name, source):
        self.source = source
        self.records = {}
        self.used = {}
        if name is None:
            return
        try:
            if not root or not isinstance(name, str) or Path(name).is_absolute():
                raise ValueError("expected a relative .bib file")
            path = (root / name).resolve()
            if not path.is_relative_to(root.resolve()) or path.suffix.lower() != ".bib":
                raise ValueError("expected a .bib file inside the document directory")
            for key, fields in entries(path.read_text(encoding="utf-8-sig")):
                if key in self.records:
                    raise ValueError(f"duplicate key {key}")
                self.records[key] = reference(fields)
            if not self.records:
                raise ValueError("no BibTeX entries")
        except (ValueError, OSError, RuntimeError) as exc:
            diagnostics.warn(f"bibliography: {exc}", source=source)

    def cite(self, content):
        links = []
        for key in re.split(r"\s*;\s*@", content):
            if key not in self.records:
                diagnostics.warn(f"unknown citation {key}", source=self.source)
                links.append("?" + escape(key))
                continue
            n = self.used.setdefault(key, len(self.used)+1)
            links.append(f'<a href="#bib-{n}" title="{escape(key)}">{n}</a>')
        return '<span class="citation">[' + ", ".join(links) + ']</span>'

    def html(self):
        if not self.used:
            return ""
        items = "".join(f'<li id="bib-{n}">{self.records[key]}</li>' for key, n in self.used.items())
        return f'<section class="bibliography"><h2>References</h2><ol>{items}</ol></section>'
