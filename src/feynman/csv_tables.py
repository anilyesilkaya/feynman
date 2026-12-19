"""Build-time CSV imports using the same wrappers and counters as pipe tables."""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path

from markdown_it.rules_block import StateBlock

from feynman import diagnostics


def block(state: StateBlock, start: int, end: int, silent: bool) -> bool:
    """A single line, :::csv path/to/file.csv, optionally preceded by attrs."""
    if state.sCount[start] - state.blkIndent >= 4:
        return False
    line = state.src[state.bMarks[start] + state.tShift[start]:state.eMarks[start]]
    parts = line.split(maxsplit=1)
    if not parts or parts[0] != ":::csv":
        return False
    if silent:
        return True
    opening = state.push("table_open", "table", 1)
    opening.map = [start, start + 1]
    rows = state.push("csv_rows", "", 0)
    rows.content = parts[1].rstrip() if len(parts) == 2 else ""
    state.push("table_close", "table", -1)
    state.line = start + 1
    return True


def _read(root: Path, name: str) -> str:
    path = Path(name)
    if path.is_absolute() or path.suffix.lower() != ".csv":
        raise ValueError("expected a relative .csv path")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()) or resolved.suffix.lower() != ".csv":
        raise ValueError("expected a CSV inside the document directory")
    if not resolved.is_file():
        raise ValueError("file not found")

    # Keep original precision, leading zeroes and literal markup. Never send
    # data cells through the Markdown parser or the cross-reference pass.
    with resolved.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if not header or any(not field.strip() for field in header):
            raise ValueError("expected a non-empty name for each column")
        cells = "".join(f'<th scope="col">{escape(field)}</th>' for field in header)
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(
                    f"line {reader.line_num} has {len(row)} fields, expected {len(header)}"
                )
            values = "".join(f"<td>{escape(value)}</td>" for value in row)
            rows.append(f"<tr>{values}</tr>")
        if not rows:
            raise ValueError("no data rows")
        return f"<thead><tr>{cells}</tr></thead><tbody>{''.join(rows)}</tbody>"


def render_rows(name: str, root: Path | None, source: str | None) -> str:
    try:
        if root is None:
            raise ValueError("no document directory")
        return _read(root, name)
    except (OSError, ValueError, csv.Error, RuntimeError) as error:
        diagnostics.warn(f":::csv {name}: {error}", source=source)
        return "<tbody><tr><td>CSV data unavailable</td></tr></tbody>"
