"""Fold ::: experiment blocks before normal executable-cell discovery.

The worker emits numeric data only. Project it onto fixed axes once, and embed
the default frame as real SVG so a printout or script-free reader still works.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from html import escape

from markdown_it.token import Token

from feynman import diagnostics


def fold(state):
    tokens = state.tokens
    output = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        i += 1
        if tok.type == "container_experiment_open":
            start = i
            while i < len(tokens) and not (
                tokens[i].type == "container_experiment_close"
                and tokens[i].level == tok.level
            ):
                i += 1
            body = tokens[start:i]
            i += 1
            tok = Token(
                "experiment", "figure", 0, info=tok.info, map=tok.map, level=tok.level
            )
            label = re.search(r"(?:^|[\s{])#([A-Za-z0-9_-]+)", tok.info)
            if label:
                tok.meta["id"] = label[1]
            title = re.search(
                r"""\btitle=(?:"([^"]+)"|'([^']+)'|([^\s}]+))""", tok.info
            )
            tok.meta["title"] = (
                next(filter(None, title.groups())) if title else "Experiment"
            )
            if (
                len(body) == 1
                and body[0].type == "fence"
                and body[0].info.strip() in ("python", "{python}")
            ):
                tok.content = body[0].content
        output.append(tok)
    state.tokens = output


def _run(code):
    try:
        run = subprocess.run(
            [sys.executable, "-m", "feynman._sweep"],
            input=code,
            check=False,
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        raise ValueError("sweep exceeded 30 seconds") from None
    if run.returncode:
        raise ValueError(run.stderr.strip()[-800:] or "experiment worker failed")
    return json.loads(run.stdout)


def _bounds(shapes, axis):
    values = [p[axis] for shape in shapes for p in shape]
    lo, hi = min(values), max(values)
    if lo == hi:
        pad = max(abs(lo) * 0.1, 1)
        lo, hi = lo - pad, hi + pad
    if not math.isfinite(hi - lo):
        raise ValueError("plot range too large")
    return lo, hi - lo


def _chart(data, title):
    xmin, dx = _bounds(data["shapes"], 0)
    ymin, dy = _bounds(data["shapes"], 1)
    shapes = []
    readings = {}
    for i, shape in enumerate(data["shapes"]):
        if len(shape) == 1:
            x, y = shape[0]
            readings[i] = f"({x:.4g}, {y:.4g})"
        coords = [
            [
                round(70 + (x - xmin) / dx * 510, 2),
                round(260 - (y - ymin) / dy * 236, 2),
            ]
            for x, y in shape
        ]
        shapes.append(
            coords[0] if len(coords) == 1 else " ".join(f"{x},{y}" for x, y in coords)
        )

    controls = []
    index = 0
    for param in data["controls"]:
        values, initial = param["values"], param["initial"]
        index = index * len(values) + initial
        name = escape(param["name"].replace("_", " "))
        value = f"{values[initial]:.12g}"
        controls.append(
            f"<label><span>{name}</span><output>{value}</output>"
            f'<input type="range" min="0" max="{len(values) - 1}" value="{initial}" '
            f'aria-label="{name}" aria-valuetext="{value}" disabled></label>'
        )
    svg = [f'<svg viewBox="0 0 620 302" role="img" aria-label="{title}">']
    for i in range(5):
        x, y = 70 + i * 127.5, 260 - i * 59
        svg.append(
            f'<path d="M{x} 24V260 M70 {y}H580"/>'
            f'<text x="{x}" y="286" text-anchor="middle">{xmin + dx * (i / 4):.3g}</text>'
            f'<text x="60" y="{y + 5}" text-anchor="end">{ymin + dy * (i / 4):.3g}</text>'
        )
    legend = []
    for j, (kind, label) in enumerate(data["series"]):
        shape_id = data["frames"][index][j]
        shape = shapes[shape_id]
        color = f"exp-color-{j % 4}"
        if label:
            reading = ""
            if kind == "point":
                reading = f' <span data-reading="{j}">{readings[shape_id]}</span>'
            legend.append(f'<span class="{color}">{escape(label)}{reading}</span>')
        if kind == "point":
            element = f'circle cx="{shape[0]}" cy="{shape[1]}" r="6"'
        else:
            element = f'polyline points="{shape}"'
        svg.append(f'<{element} class="{color}" data-shape=""/>')
    svg.append("</svg>")
    # All author strings are escaped in markup. Only numbers and projected
    # coordinates ever reach the small browser-side frame switcher.
    payload = json.dumps(
        {
            "values": [p["values"] for p in data["controls"]],
            "frames": data["frames"],
            "shapes": shapes,
            "readings": readings,
        },
        separators=(",", ":"),
    )
    return (
        f'<div data-experiment="{escape(payload)}">{"".join(svg)}'
        f'<div class="exp-legend" aria-live="polite">{"".join(legend)}</div>'
        f'<div class="exp-controls">{"".join(controls)}'
        '<button type="button" disabled>Reset</button></div></div>'
    )


def render(token, target, cache, listing):
    title = escape(token.meta["title"])
    anchor = f' id="{escape(token.meta["id"])}"' if "id" in token.meta else ""
    marker = f"{escape(target.marker)} · " if target else ""
    try:
        if not token.content.strip():
            raise ValueError("expected exactly one fenced Python block")
        data = cache.get("_sweep.py", token.content, lambda: _run(token.content))
        chart = _chart(data, title)
    except (OSError, ValueError) as exc:
        diagnostics.warn(
            f"experiment: {exc}",
            source=cache.source,
            line=token.map[0] + 1 if token.map else None,
        )
        chart = f'<p role="alert">Experiment failed. {escape(str(exc))}</p>'
    return (
        f'<figure class="feynman-experiment"{anchor}>'
        f"<figcaption>{marker}{title}</figcaption>{chart}"
        f"<details><summary>View Python source</summary>{listing}</details></figure>"
    )
