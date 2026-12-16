"""Plain prose for indexing and read-time estimates."""

from html.parser import HTMLParser

# Tags whose text content is machine data, not prose, and must not pollute the
# search index (viz payloads ride in <script type="application/json">).
_SKIP_TEXT_TAGS = {"script", "style"}


class _TextExtractor(HTMLParser):
    """Collect human-readable text from rendered body HTML, skipping data tags."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._chunks: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: object) -> None:
        if tag in _SKIP_TEXT_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TEXT_TAGS and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._chunks.append(data)

    @property
    def text(self) -> str:
        # Collapse whitespace so the index is compact and word-based.
        return " ".join("".join(self._chunks).split())


def html_to_text(html: str) -> str:
    """Return the collapsed plain text of ``html`` (script/style stripped)."""
    parser = _TextExtractor()
    parser.feed(html)
    return parser.text
