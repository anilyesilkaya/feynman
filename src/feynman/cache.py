"""Content-addressed execution cache. HTML and navigation always render afresh."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
import tempfile
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict
from functools import lru_cache
from importlib import metadata
from pathlib import Path

from feynman import __version__, diagnostics
from feynman.execute import CellResult

_directory: ContextVar[Path | None] = ContextVar(
    "cache_dir", default=Path(".feynman-cache")
)


@contextmanager
def session(directory: Path | None):
    token = _directory.set(directory)
    try:
        yield
    finally:
        _directory.reset(token)


@lru_cache(maxsize=1)
def _environment():
    packages = sorted(
        (dist.name or "", dist.version or "") for dist in metadata.distributions()
    )
    return [__version__, sys.executable, sys.version, platform.platform(), packages]


def _digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


class DocumentCache:
    """One key per independent experiment or per complete shared-kernel notebook."""

    def __init__(self, source, meta):
        self.source = source
        self.directory = _directory.get()
        self.cells_enabled = meta.get("cache") is True
        if not source or meta.get("cache") is False:
            self.directory = None
        inputs = meta.get("cache_inputs", [])
        if not isinstance(inputs, list) or not all(isinstance(p, str) for p in inputs):
            diagnostics.warn("cache_inputs must be a list of file paths", source=source)
            self.directory = None
            inputs = []
        self.inputs = {}
        for name in inputs:
            path = (Path(source).parent if source else Path.cwd()) / name
            try:
                self.inputs[name] = _digest(path)
            except OSError as exc:
                diagnostics.warn(f"cache input: {exc}", source=source)
                self.directory = None

    def get(self, worker, code, compute):
        if self.directory is None:
            return compute()
        key = [
            str(Path(self.source).resolve()),
            str(Path.cwd()),
            _environment(),
            _digest(Path(__file__).with_name(worker)),
            self.inputs,
            code,
        ]
        digest = hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()
        path = self.directory / (digest + ".json")
        try:
            data = path.read_bytes()
            checksum, payload = data.split(b"\n", 1)
            if hashlib.sha256(payload).hexdigest().encode() == checksum:
                return json.loads(payload)
        except (OSError, ValueError):
            pass
        result = compute()
        if result is None:
            return None
        payload = json.dumps(result, separators=(",", ":")).encode()
        tmp = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                tmp = Path(f.name)
                f.write(hashlib.sha256(payload).hexdigest().encode() + b"\n" + payload)
            os.replace(tmp, path)
        except OSError as exc:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
            diagnostics.warn(f"cannot write execution cache: {exc}", source=self.source)
        return result

    def cells(self, sources, execute):
        if not sources or not self.cells_enabled or not self.directory:
            return execute(sources)
        results = []

        def compute():
            results.extend(execute(sources))
            if any(r.error for r in results):
                return None
            return [asdict(r) for r in results]

        stored = self.get("execute.py", sources, compute)
        return results if stored is None else [CellResult(**r) for r in stored]
