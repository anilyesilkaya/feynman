"""Read numeric CSV series at build time. The table doubles as the plot data."""
import csv
import math
from html import escape
from pathlib import Path

import yaml

from feynman import diagnostics


def render(text, root, source, caption):
    try:
        spec = yaml.safe_load(text)
        if not isinstance(spec, dict) or not root:
            raise ValueError("expected plot options and a document directory")
        name = spec.get("csv")
        if not isinstance(name, str) or Path(name).is_absolute():
            raise ValueError("expected a relative CSV path")
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or path.suffix.lower() != ".csv":
            raise ValueError("expected a CSV inside the document directory")
        scales = [spec.get(k, "linear") for k in ("xscale", "yscale")]
        mode = spec.get("type", "line")
        if mode not in ("line", "scatter") or any(s not in ("linear", "log") for s in scales):
            raise ValueError("use line or scatter with linear or log axes")
        y = spec.get("y")
        labels = [spec.get("x")] + (y if isinstance(y, list) else [y])
        if len(labels) < 2 or not all(isinstance(s, str) and s for s in labels):
            raise ValueError("specify x and at least one y column")
        rows = []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, [])
            if any(header.count(s) != 1 for s in labels):
                raise ValueError("missing or ambiguous column name")
            columns = [header.index(s) for s in labels]
            for row in reader:
                if not row:
                    continue
                if len(row) != len(header):
                    raise ValueError(f"wrong column count at line {reader.line_num}")
                values = [float(row[i]) for i in columns]
                for i, value in enumerate(values):
                    if not math.isfinite(value) or (scales[min(i, 1)] == "log" and value <= 0):
                        raise ValueError(f"invalid {labels[i]} at line {reader.line_num} "
                                         "(log axes require positive values)")
                cells = "".join(f"<td>{v}</td>" for v in values)
                rows.append(f"<tr>{cells}</tr>")
        if not rows:
            raise ValueError("empty series")
    except (ValueError, OSError, RuntimeError, csv.Error, yaml.YAMLError) as error:
        diagnostics.warn(f"plot: {error}", source=source)
        return "<p>Plot unavailable</p>"
    headings = "".join(f'<th scope="col">{escape(s)}</th>' for s in labels)
    title = caption(str(spec.get("caption", "")))
    return (
        f'<figure class="science-plot" data-x="{scales[0]}" data-y="{scales[1]}" data-mode="{mode}">'
        f'<details><summary>Data · {len(rows)} samples</summary><table><thead><tr>{headings}'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table></details>'
        f'<figcaption>{title}</figcaption></figure>\n'
    )
