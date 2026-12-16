"""Build-time worker for trusted Python experiments. Only the standard library is required."""

import ast
import contextlib
import itertools
import json
import math
import os
import sys


def number(value):
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("slider and plot values must be finite")
    return n


def slider(lo, hi, step=None, *, default=None):
    lo, hi = number(lo), number(hi)
    default = lo if default is None else number(default)
    step = number(step) if step is not None else (hi - lo) / 20
    if not lo < hi or not lo <= default <= hi or step <= 0:
        raise ValueError("expected min < max, a positive step and a default in range")
    intervals = (hi - lo) / step
    if not math.isfinite(intervals) or intervals > 1000:
        raise ValueError("use a larger slider step (at most 1000 intervals)")
    # Include both endpoints and the requested default, even between samples.
    values = {float(f"{v:.12g}") for v in (lo, hi, default)}
    values.update(
        float(f"{lo + i * step:.12g}") for i in range(1, math.ceil(intervals))
    )
    if len(values) < 2:
        raise ValueError("slider range is too small")
    values = sorted(values)
    return {"values": values, "initial": values.index(float(f"{default:.12g}"))}


def compile_sweep(source):
    tree = ast.parse(source, filename="<experiment>")
    params = {}
    for statement in tree.body:
        if not isinstance(statement, ast.Assign):
            continue
        call = statement.value
        if not (
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Name)
            and call.func.id == "slider"
        ):
            continue
        if len(statement.targets) != 1 or not isinstance(
            statement.targets[0], ast.Name
        ):
            raise ValueError("assign each slider to one variable")
        name = statement.targets[0].id
        if name in params:
            raise ValueError(f"duplicate slider {name}")
        args = [ast.literal_eval(arg) for arg in call.args]
        kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
        params[name] = slider(*args, **kwargs)
        # Bind the sweep value at the original declaration, even after imports.
        statement.value = ast.parse(f"__params__[{name!r}]", mode="eval").body
    if not params:
        raise ValueError("declare a slider, e.g. w = slider(-5, 5, default=2)")
    grid = [p["values"] for p in params.values()]
    if math.prod(map(len, grid)) > 1024:
        raise ValueError("more than 1024 frames, increase the slider step")
    helpers = {"math": math}
    if any(isinstance(n, ast.Name) and n.id == "np" for n in ast.walk(tree)):
        import numpy as np

        helpers["np"] = np
    code = compile(ast.fix_missing_locations(tree), "<experiment>", "exec")
    frames, shapes, series = [], {}, []
    size = 0

    def draw(values):
        frame, labels = [], []

        def add(kind, label, coords):
            nonlocal size
            labels.append([kind, str(label)])
            if len(labels) > 12:
                raise ValueError("at most 12 series per frame")
            if coords not in shapes:
                size += len(coords)
                if size > 75000:
                    raise ValueError(
                        "more than 75000 unique plot samples, use fewer points"
                    )
                shapes[coords] = len(shapes)
            frame.append(shapes[coords])

        def plot(x, y, label=""):
            points = tuple(
                (number(a), number(b))
                for a, b in itertools.islice(zip(x, y, strict=True), 4097)
            )
            if not 2 <= len(points) <= 4096:
                raise ValueError("plot expects 2 to 4096 coordinate pairs")
            add("line", label, points)

        def point(x, y, label=""):
            add("point", label, ((number(x), number(y)),))

        scope = {
            "__params__": dict(zip(params, values)),
            "plot": plot,
            "point": point,
            **helpers,
            "__name__": "__main__",
        }
        exec(code, scope)  # noqa: S102 - explicitly trusted author code, as in notebooks
        return frame, labels

    for values in itertools.product(*grid):
        frame, labels = draw(values)
        if not labels or (series and labels != series):
            raise ValueError(
                "draw the same plot/point series and labels in every frame"
            )
        series = labels
        frames.append(frame)

    return {
        "controls": [dict(name=k, **v) for k, v in params.items()],
        "series": series,
        "shapes": list(shapes),
        "frames": frames,
    }


if __name__ == "__main__":
    try:
        with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
            result = compile_sweep(sys.stdin.read())
        print(json.dumps(result, allow_nan=False, separators=(",", ":")))
    except Exception as exc:  # noqa: BLE001 - report any error in author code
        sys.exit(f"{type(exc).__name__}: {exc}")
