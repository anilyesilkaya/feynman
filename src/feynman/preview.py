"""Loopback-only draft preview with rebuilds and automatic browser reload."""

from __future__ import annotations

import os
import sys
import tempfile
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from feynman import diagnostics
from feynman.collection import build_all
from feynman.publishing import install


class _Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def _snapshot(source, cache_dir):
    files = {}
    excluded = cache_dir.resolve() if cache_dir else None
    for directory, children, names in os.walk(source):
        root = Path(directory)
        children[:] = [
            name
            for name in children
            if not name.startswith(".")
            and name not in {"_site", "__pycache__", "venv"}
            and (root / name).resolve() != excluded
        ]
        for name in names:
            path = root / name
            try:
                stat = path.stat()
                files[path] = (stat.st_size, stat.st_mtime_ns)
            except FileNotFoundError:
                continue  # editor atomic save
    return files


def _rebuild(source: Path, output: Path):
    with tempfile.TemporaryDirectory() as temp, diagnostics.session():
        stage = Path(temp)
        build_all(source, stage, include_drafts=True)
        stamp = str(time.time_ns())
        for page in stage.rglob("*.html"):
            root = "../" * (len(page.relative_to(stage).parts) - 1)
            script = f"""<script>
setInterval(async () => {{
  try {{
    const res = await fetch("{root}__revision", {{cache: "no-store"}});
    if (res.ok && await res.text() !== "{stamp}") location.reload();
  }} catch {{ /* preview server stopped */ }}
}}, 750);
</script>"""
            html = page.read_text(encoding="utf-8")
            page.write_text(
                html.replace("</body>", script + "</body>"), encoding="utf-8"
            )
        install(stage, output)
        (output / "__revision").write_text(stamp, encoding="ascii")


def serve(source, port, cache_dir):
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp)
        handler = partial(_Handler, directory=str(output))
        with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
            previous = _snapshot(source, cache_dir)
            _rebuild(source, output)
            Thread(target=server.serve_forever, daemon=True).start()
            print(
                f"Preview including drafts at http://127.0.0.1:{server.server_port}/",
                flush=True,
            )
            try:
                while True:
                    time.sleep(0.6)
                    current = _snapshot(source, cache_dir)
                    if current != previous:
                        previous = current
                        try:
                            _rebuild(source, output)
                            print("Rebuilt preview", flush=True)
                        except (OSError, ValueError, RuntimeError) as exc:
                            print(f"Preview rebuild failed: {exc}", file=sys.stderr)
            except KeyboardInterrupt:
                return 0
            finally:
                server.shutdown()
