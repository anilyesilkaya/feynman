"""Build-time worker for trusted Python walkthroughs (not a sandbox)."""
from __future__ import annotations

import contextlib
import inspect
import json
import os
import sys

MAX_FRAMES = 256
MAX_FRAME_BYTES = 16_384
MAX_TOTAL_BYTES = 1_000_000
MAX_ARRAY = 64
MAX_VARIABLES = 32
MAX_LINES = 500


def compile_trace(code: str) -> list[dict]:
    lines = code.splitlines()
    if not 1 <= len(lines) <= MAX_LINES:
        raise ValueError(f"walkthrough must contain 1–{MAX_LINES} source lines")
    if len(code.encode("utf-8")) > 64_000:
        raise ValueError("walkthrough source exceeds 64 KB")
    frames: list[dict] = []
    total = 0

    def record(*, line=None, variables=None, note="", array=None, active=()):
        """Snapshot a completed operation, optionally highlighting an array."""
        nonlocal total
        if line is None:
            line = max(1, inspect.currentframe().f_back.f_lineno - 1)
        if type(line) is not int or not 1 <= line <= len(lines):
            raise ValueError(f"record line must be between 1 and {len(lines)}")
        if len(frames) >= MAX_FRAMES:
            raise ValueError(f"walkthrough exceeds {MAX_FRAMES} frames")
        variables = {} if variables is None else variables
        if (not isinstance(variables, dict) or len(variables) > MAX_VARIABLES
                or any(not isinstance(k, str) for k in variables)):
            raise ValueError(f"variables must be a mapping of at most {MAX_VARIABLES} string keys")
        if not isinstance(note, str):
            raise ValueError("note must be text")
        if array is not None and (not isinstance(array, (list, tuple)) or len(array) > MAX_ARRAY):
            raise ValueError(f"array must be a list or tuple of at most {MAX_ARRAY} items")
        if not isinstance(active, (list, tuple)) or any(
            type(i) is not int or array is None or not 0 <= i < len(array) for i in active
        ):
            raise ValueError("active must contain valid zero-based array indices")
        frame = dict(line=line, variables=variables, note=note, array=array, active=list(active))
        try:
            serialized = json.dumps(frame, allow_nan=False, ensure_ascii=True, separators=(",", ":"))
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError(f"record values must be finite JSON data: {exc}") from None
        if len(serialized) > MAX_FRAME_BYTES or total + len(serialized) > MAX_TOTAL_BYTES:
            raise ValueError("walkthrough snapshot data exceeds size limit")
        total += len(serialized)
        # Round-trip immediately: later mutations cannot change earlier frames.
        frames.append(json.loads(serialized))

    exec(compile(code, "<walkthrough>", "exec"), {"record": record, "__name__": "__walkthrough__"})
    if not frames:
        raise ValueError("walkthrough must call record() at least once")
    return frames


def main() -> int:
    try:
        # Author print statements must never corrupt the JSON protocol.
        with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
            frames = compile_trace(sys.stdin.read())
        json.dump(frames, sys.stdout, allow_nan=False, separators=(",", ":"))
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
