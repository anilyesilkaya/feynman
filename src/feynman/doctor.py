"""Non-executing checks for a Feynman installation and site configuration."""
from __future__ import annotations

import sys
from importlib import resources, util
from pathlib import Path

from feynman import __version__, blog, diagnostics


def run_doctor(source_dir: Path | None = None) -> int:
    print(f"Feynman {__version__} · Python {sys.version.split()[0]}")
    failed = False
    for module in ("markdown_it", "mdit_py_plugins", "latex2mathml", "pygments", "jinja2", "yaml"):
        available = util.find_spec(module) is not None
        print(f"{'OK' if available else 'MISSING'}  {module}")
        failed |= not available
    assets = resources.files("feynman.assets")
    for name in ("feynman.js", "theme.css", "base.html.j2"):
        available = assets.joinpath(name).is_file()
        print(f"{'OK' if available else 'MISSING'}  asset {name}")
        failed |= not available
    execution = all(util.find_spec(name) is not None for name in ("nbclient", "nbformat", "ipykernel"))
    print("OK  notebook dependencies (kernel startup not tested)" if execution else 'Optional: install "feynman[exec]" for executable cells')
    editor = resources.files("feynman").joinpath("editor", "index.html").is_file()
    print("OK  SVG editor" if editor else "Optional: initialise the SVG editor submodule for feynman draw")
    if source_dir is not None:
        if not source_dir.is_dir():
            print(f"MISSING  content directory: {source_dir}")
            failed = True
        else:
            with diagnostics.session(strict=True) as diags:
                blog.load(source_dir, "", "")
            failed |= diags.should_fail()
            if not diags.should_fail():
                print(f"OK  content directory: {source_dir}")
    print("Fix the reported problems before building." if failed else "Ready. Run feynman build <file.md> --strict to validate a document.")
    return int(failed)
