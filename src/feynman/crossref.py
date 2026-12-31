"""Cross-referencing: typed labels and ``@``-references within one document.

An author labels an element with a *typed* id -- ``#eq-euler``, ``#fig-bars``,
``#sec-intro``, ``#lst-greet``, ``#viz-sweep`` -- and refers to it in prose as
``@fig-bars``. At build time the target is auto-numbered by its type and the
reference renders as a clickable "Figure 1" / "Equation 2" pointing at the
target's anchor. Everything is resolved at build time; no JavaScript ships.

The mechanism is a *pre-pass* over the parsed token stream
(:func:`collect_targets`), mirroring how :mod:`feynman.render` already pre-scans
tokens for viz directives and executable cells. Numbers must be known before
rendering because a reference can point *forward* to an element that has not been
emitted yet. The registry :data:`PREFIX_KINDS` maps each label prefix to a
counter and a display word; it is the single source of truth for numbering,
analogous to ``VIZ_TYPES`` in :mod:`feynman.directives`.

Two counters intentionally coincide: ``fig-`` (a figure from a ``{python}`` cell)
and ``viz-`` (a ``:::viz`` block) share the *figures* counter, so a reader sees
one continuous "Figure N" sequence across both kinds of picture.

Sections are the exception to "numbered here": their numbers are also *shown* on
the page -- printed on the heading by the theme and repeated in the sidebar
contents -- so :func:`number_headings` computes each heading's number once, onto
the token, and the theme CSS and ``feynman.js`` display that value rather than
counting headings again. See its docstring for why.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from html import escape

from markdown_it.token import Token

from feynman import directives, figures

# A reference: ``@`` then a lowercase prefix, a hyphen, and a slug. The prefix is
# lowercase-only so a stray "@" in prose (or a bare "@handle") never matches; the
# hyphen requirement means "@2024" and "@foo" are ignored too.
REF_RE = re.compile(r"@([a-z]+-[A-Za-z0-9_-]+)")

# ``{#label}`` inside a fence info string or a viz directive's brace body.
_BRACE_ID_RE = re.compile(r"\{#([A-Za-z0-9_-]+)\}")

# A trailing ``{#sec-...}`` on a heading line (pandoc/Quarto spelling). Captured
# by :func:`section_id_rule` and stripped from the visible heading text.
_TRAILING_ID_RE = re.compile(r"\s*\{#([A-Za-z0-9_-]+)\}\s*$")

_EXECUTABLE_INFO = "{python}"


@dataclass(frozen=True)
class Kind:
    """A reference kind: which counter a prefix feeds and how it reads."""

    prefix: str
    word: str  # display word: "Figure", "Equation", "Section", "Listing"
    counter: str  # counter bucket; two prefixes may share one


# The registry. Prefix -> kind. ``fig`` and ``viz`` deliberately share the
# ``figures`` counter so pictures number continuously across both.
PREFIX_KINDS: dict[str, Kind] = {
    "sec": Kind("sec", "Section", "sections"),
    "eq": Kind("eq", "Equation", "equations"),
    "fig": Kind("fig", "Figure", "figures"),
    "exp": Kind("exp", "Figure", "figures"),
    "viz": Kind("viz", "Figure", "figures"),
    "lst": Kind("lst", "Listing", "listings"),
    "tbl": Kind("tbl", "Table", "tables"),
    "walk": Kind("walk", "Walkthrough", "walkthroughs"),
    "q": Kind("q", "Exercise", "exercises"),
    "der": Kind("der", "Derivation", "derivations"),
}


@dataclass(frozen=True)
class Target:
    """A labelled, numbered element that references can point at.

    In a single document ``chapter`` is ``None`` and numbering is a plain
    running count ("Figure 1"). In a *book* build the multi-document builder
    stamps each target with its owning chapter's number and page URL, so
    numbering reads per-chapter ("Figure 3.2") and a reference from another
    chapter can resolve to ``chapter-3.html#fig-bars`` instead of a bare anchor.
    """

    label: str  # the full id, e.g. "fig-bars"; also the anchor
    kind: Kind
    number: int
    #: The owning chapter's number in a book build, or ``None`` standalone.
    chapter: int | None = None
    #: The page URL the target lives on, for cross-file references ("" = same
    #: page, so the reference stays a bare ``#anchor``).
    chapter_url: str = ""
    #: For a section only: its position in the heading hierarchy, e.g. ``(2, 1)``
    #: for the first ``###`` under the second ``##``, as read back from the
    #: heading token that :func:`number_headings` stamped. Figures, equations,
    #: tables and listings run on flat counters and leave this ``None``, keeping
    #: :attr:`number` the whole story for them.
    path: tuple[int, ...] | None = None

    @property
    def _number_text(self) -> str:
        """The bare number a reference/marker shows: ``2``, ``2.1``, ``3.2``.

        A section reads as its position in the heading hierarchy, because that is
        what the reader can see -- the number a theme prints on the heading and
        the sidebar contents repeats, both taken from the same
        :data:`SECTION_NUMBER_ATTR` this path came from. A flat running count over
        labelled sections only, which is what this used to be, matched neither as
        soon as a document had a subsection or an unlabelled heading.
        """
        base = ".".join(str(n) for n in self.path) if self.path else str(self.number)
        if self.chapter is None:
            return base
        return f"{self.chapter}.{base}"

    @property
    def reference_text(self) -> str:
        """How a reference to this target reads, e.g. ``Figure 1`` / ``Figure 3.2``."""
        return f"{self.kind.word} {self._number_text}"

    @property
    def marker(self) -> str:
        """The element's own caption/badge text.

        Equations get a bare parenthesised number ``(1)``; figures and listings
        repeat the word ("Figure 1"). Sections carry no badge -- the heading is
        its own label and the sidebar already numbers it.
        """
        if self.kind.prefix == "eq":
            return f"({self._number_text})"
        if self.kind.prefix == "sec":
            return ""
        return f"{self.kind.word} {self._number_text}"


def _prefix_of(label: str) -> str:
    return label.split("-", 1)[0]


def brace_id(info: str) -> str | None:
    """Return the ``{#id}`` embedded in a fence/viz info string, if any."""
    match = _BRACE_ID_RE.search(info or "")
    return match.group(1) if match else None


def parse_cell_label(source: str) -> str | None:
    """Return the ``#| label:`` value from a ``{python}`` cell's source.

    Mirrors the ``#|`` option convention parsed in :mod:`feynman.render`; here
    we only need the label, so this stays a small, focused reader.
    """
    for line in source.splitlines():
        stripped = line.lstrip()
        if not stripped.startswith("#|"):
            break  # options are a contiguous leading block
        directive = stripped.split("#|", 1)[1].strip()
        if directive.startswith("label:"):
            return directive.split(":", 1)[1].strip() or None
    return None


#: The attribute :func:`number_headings` writes and everything else reads.
SECTION_NUMBER_ATTR = "data-section-number"


def number_headings(state) -> None:
    """Core rule: stamp every heading with its position in the hierarchy.

    This is *the* section-numbering authority. A section number is the one number
    in the system a reader can check against the page, because it is printed on
    the heading and repeated in the sidebar contents -- so all three places have
    to say the same thing. They used to compute it independently (a counter here,
    a CSS ``counter()`` in the article theme, a loop in ``feynman.js``), which
    agreed only for a flat document and drifted apart as soon as one appeared
    with subsections, an unlabelled heading, or an ``h4``. Now the number is
    computed once, written onto the token as :data:`SECTION_NUMBER_ATTR`, and
    merely *displayed* by the theme CSS and the sidebar.

    Every heading is counted, labelled or not: skip the unlabelled ones and
    "Section 3" starts meaning the fourth heading on the page.
    """
    # A stack of per-level counts: ``[2, 1]`` means the first ``###`` of the
    # second ``##``.
    path: list[int] = []
    for token in state.tokens:
        if token.type != "heading_open":
            continue
        level = int(token.tag[1:]) if token.tag[1:].isdigit() else 2
        # ``h2`` is depth 1: by convention ``#`` is the page title, so a document
        # of ``##`` sections numbers 1, 2, 3 rather than 2.1, 2.2.
        depth = max(1, level - 1)
        if depth > len(path):
            # A skipped level (an ``h4`` straight under an ``h2``) still has to
            # land somewhere; pad with 1s to keep the path well-formed.
            path.extend([1] * (depth - len(path) - 1))
            path.append(1)
        else:
            del path[depth:]
            path[depth - 1] += 1
        token.attrSet(SECTION_NUMBER_ATTR, ".".join(str(n) for n in path))


def heading_path(token: Token) -> tuple[int, ...] | None:
    """Read back the path :func:`number_headings` stamped on a heading token."""
    raw = token.attrGet(SECTION_NUMBER_ATTR)
    if not raw:
        return None
    return tuple(int(n) for n in str(raw).split(".") if n.isdigit())


def prefix_heading_numbers(tokens: list[Token], chapter: int) -> None:
    """Prefix every stamped heading number with its chapter, in place.

    In a book, :attr:`Target.reference_text` reads "Section 3.1" -- chapter 3,
    section 1 -- so the number printed on the heading and shown in the sidebar has
    to carry the chapter too, or a reader follows "Section 3.1" to a heading
    labelled "1".
    """
    for token in tokens:
        if token.type != "heading_open":
            continue
        local = token.attrGet(SECTION_NUMBER_ATTR)
        if local:
            token.attrSet(SECTION_NUMBER_ATTR, f"{chapter}.{local}")


def collect_targets(
    tokens: list[Token], *, chapter: int | None = None, chapter_url: str = ""
) -> tuple[dict[str, Target], list[str]]:
    """Number every labelled element in document order.

    Returns the label -> :class:`Target` map plus a list of human-readable
    warnings (unknown prefix, duplicate label) for the caller to surface. Runs
    *after* :func:`section_id_rule`, so ``heading_open`` tokens already carry
    their explicit ``sec-`` ids.

    ``chapter`` / ``chapter_url`` are set by the book builder so a chapter's
    targets number per-chapter ("Figure 3.2") and carry the page URL a
    cross-chapter reference resolves against. Standalone builds pass neither,
    reproducing the flat "Figure 1" numbering. Counters are local to this call,
    so each chapter restarts its figures/equations/... at 1.

    Section numbers are *not* counted here: :func:`number_headings` already put
    each heading's path on its token, and this reads it back, so a reference and
    the heading it points at cannot disagree.
    """
    targets: dict[str, Target] = {}
    warnings: list[str] = []
    counters: dict[str, int] = {}

    def register(label: str | None, path: tuple[int, ...] | None = None) -> None:
        if not label:
            return
        # A label whose prefix is not a cross-reference kind is a plain anchor
        # id (e.g. `#| label: my-cell`), which predates cross-referencing -- skip
        # it silently. A genuine typo surfaces instead as a dangling-reference
        # warning from the `@ref` side, so nothing is lost.
        kind = PREFIX_KINDS.get(_prefix_of(label))
        if kind is None:
            return
        if label in targets:
            warnings.append(f"duplicate cross-reference label {label!r}; first wins.")
            return
        number = counters.get(kind.counter, 0) + 1
        counters[kind.counter] = number
        targets[label] = Target(label, kind, number, chapter, chapter_url, path)

    for tok in tokens:
        if tok.type == "math_block_label":
            register(tok.info.strip())
        elif tok.type == "heading_open":
            # ``number_headings`` has already stamped this token with its path, so
            # the number a reference shows is literally the one printed on the
            # heading. Only a ``sec-`` id makes the heading referenceable.
            hid = tok.attrGet("id")
            if hid and _prefix_of(hid) == "sec":
                register(hid, heading_path(tok))
        elif tok.type == "fence":
            if tok.info.strip() == _EXECUTABLE_INFO:
                register(parse_cell_label(tok.content))
            else:
                register(brace_id(tok.info))
        elif tok.type in ("experiment", "walkthrough", "container_question_open", "container_derivation_open"):
            register(tok.meta.get("id"))
        elif tok.type == "container_viz_open":
            # The viz id (``#viz-...``) is parsed by the directive module, so
            # the label we register is exactly the id it puts on the <figure>.
            register(directives.parse_params(tok.info).get("id"))
        elif tok.type == "container_figure_open":
            # A ``:::figure`` with a ``#fig-...`` id joins the shared figures
            # counter, numbering continuously with cells and viz blocks.
            register(figures.parse_figure_params(tok.info).get("id"))
        elif tok.type == "table_open":
            # A ``{#tbl-...}`` block-attribute line above a pipe table (via
            # ``attrs_block_plugin``) lands as the token's ``id``; a ``tbl-`` id
            # joins the standalone Table counter. The renderer moves this id onto
            # the wrapping <figure> for anchoring.
            register(tok.attrGet("id"))

    return targets, warnings


def iter_ref_labels(tokens: list[Token]) -> Iterator[str]:
    """Yield the label of every ``@``-reference in the token stream.

    References are inline tokens, so we descend into each ``inline`` token's
    children. Used to warn about references with no matching target.
    """
    for tok in tokens:
        if tok.type == "inline" and tok.children:
            for child in tok.children:
                if child.type == "xref":
                    yield child.content


def dangling_ref_warnings(
    tokens: list[Token], targets: dict[str, Target]
) -> list[str]:
    """Warn once per reference whose label resolves to no target."""
    warnings: list[str] = []
    seen: set[str] = set()
    for label in iter_ref_labels(tokens):
        if label in targets or label in seen:
            continue
        seen.add(label)
        warnings.append(f"reference @{label} has no matching label in this document.")
    return warnings


# --- markdown-it hooks -----------------------------------------------------
def xref_rule(state, silent) -> bool:
    """Inline rule: tokenise ``@prefix-slug`` as an ``xref`` token.

    Guards against e-mail addresses and handles by refusing to start a match
    when the ``@`` is preceded by an alphanumeric, another ``@``, or a dot -- so
    ``me@x-y.com`` and ``list@fig.co`` are left untouched.
    """
    pos = state.pos
    if state.src[pos] != "@":
        return False
    if pos > 0 and (state.src[pos - 1].isalnum() or state.src[pos - 1] in "@."):
        return False
    match = REF_RE.match(state.src, pos)
    if not match:
        return False
    if not silent:
        token = state.push("xref", "", 0)
        token.content = match.group(1)
    state.pos = match.end()
    return True


def section_id_rule(state) -> None:
    """Core rule: honour a trailing ``{#sec-...}`` on a heading.

    The ``anchors`` plugin (a core-ruler pass we run before this) sets every
    heading's ``id`` from an auto-slug of its text. Registering this rule
    *after* ``anchor`` lets an explicit ``{#sec-...}`` win: we strip the marker
    from the visible heading text and set the id to the author's label.
    """
    tokens = state.tokens
    for idx, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        inline = tokens[idx + 1]
        match = _TRAILING_ID_RE.search(inline.content)
        if not match:
            continue
        inline.content = _TRAILING_ID_RE.sub("", inline.content)
        if inline.children:
            # Strip the marker from the last text child that still carries it.
            for child in reversed(inline.children):
                if child.type == "text" and _TRAILING_ID_RE.search(child.content):
                    child.content = _TRAILING_ID_RE.sub("", child.content)
                    break
        token.attrSet("id", match.group(1))


def render_xref(target: Target | None, label: str, current_url: str = "") -> str:
    """Render one reference: a link when resolved, marked raw text when not.

    ``current_url`` is the URL of the page being rendered. When the target lives
    on a *different* page (a cross-chapter reference in a book), the href is
    prefixed with that page's URL; a same-page target stays a bare ``#anchor``.
    """
    if target is None:
        return f'<span class="feynman-xref feynman-xref-broken">@{escape(label)}</span>'
    prefix = target.chapter_url if target.chapter_url != current_url else ""
    href = f"{prefix}#{escape(target.label, quote=True)}"
    return (
        f'<a class="feynman-xref" href="{escape(href, quote=True)}">'
        f"{escape(target.reference_text)}</a>"
    )
