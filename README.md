# Feynman

**Write technical explanations that readers can explore, not just read.**

Feynman is a Python-native static-site generator for engineers, scientists and
educators. Write plain Markdown with mathematics, Python and interactive
learning components. Publish as standalone HTML, a searchable blog or a book.

[Live examples](https://feynman.yesilkaya.dev/) ·
[Authoring reference](docs/reference.md) ·
[Learning components](docs/learning.md) ·
[Agent guide](AGENTS.md)

No reader-side Python runtime, application server or CDN is required. Local
assets and interactive data can be bundled into a single offline HTML file.

## Get started in two minutes

Requires Python 3.10 or newer.

```bash
git clone https://github.com/anilyesilkaya/feynman.git
cd feynman
python -m pip install -e .
python -m feynman init my-first-page.md --minimal
python -m feynman build my-first-page.md --inline --strict
```

Open `_site/my-first-page.html` in your browser. Edit the Markdown, rebuild,
and share the HTML file with anyone.

For the full example site, including executed notebook cells, install the demo
extras and run:

```bash
python -m pip install -e ".[demo]"
python -m feynman serve examples
```

Open the local URL printed by the command. Your browser reloads when the
Markdown changes. Run `feynman doctor examples` to check your setup.

## Write your first interactive article

Save the following as `hello.md`:

````markdown
---
title: Why square a number?
---

## Explore

The squared error is $L(w)=w^2$.

::: experiment {#exp-loss title="Move the estimate"}
```python
w = slider(-3, 3, step=0.25, default=2)
xs = [i / 10 for i in range(-30, 31)]
plot(xs, [x*x for x in xs], label="Loss")
point(w, w*w, label="Estimate")
```
:::

:::: question {type=multiple-choice}
Where is the loss smallest?

- [ ] $w=2$
- [x] $w=0$
- [ ] $w=-3$

::: explanation
The square of any real number is nonnegative, and zero is the minimum.
:::
::::
````

Build with `feynman build hello.md --inline --strict`. The slider runs from
precomputed Python results; the exercise works locally in the browser.

## Explore the fresh examples

| Example | What you'll learn |
| --- | --- |
| [Your first Feynman page](examples/getting-started.md) | Markdown, equations, code, navigation and a question |
| [Why the mean works](examples/learn-the-mean.md) | Python sliders, progressive derivations and numerical questions |
| [Binary search](examples/binary-search.md) | Recorded Python walkthroughs, synchronised code and state, programming exercises |
| [Scientific measurement report](examples/scientific-report.md) | CSV data, interactive plots, SVG figures, citations and article layout |
| [Probability mini-book](examples/probability/01-outcomes.md) | Chapters, per-chapter numbering and cross-chapter links |
| [Visualisation gallery](examples/visualisation-gallery.md) | Built-in shapes and scroll-driven diagrams |
| [API reference](examples/reference-card.md) | Compact spec layout, tables and API documentation |
| [Computational notebook](examples/computational-notebook.md) | Build-time Python output and generated figures (optional execution extra) |

Each example is the real Markdown source; copy and modify it. The live site
renders the same source.

## Choose your workflow

| You want to… | Command |
| --- | --- |
| Build a portable HTML page | `feynman build note.md` |
| Share a standalone HTML file | `feynman build note.md --inline` |
| Start a technical blog | `feynman new "My article"` |
| Preview posts and drafts | `feynman serve` |
| Validate before publishing | `feynman check --drafts` |
| Generate a Pages-ready site | `feynman publish` |
| Build an ordered book | `feynman book chapters/` |
| Diagnose your installation | `feynman doctor` |

For publishing on GitHub Pages, see [deployment](docs/reference.md#deployment).

## What you can write

- **Technical prose:** CommonMark, native MathML, numbered cross-references,
  syntax-highlighted code, tables, callouts and embedded SVG.
- **Interactive explanations:** sliders computed in Python, scroll-driven
  visualisations, recorded algorithm walkthroughs, exercises and progressive
  derivations. See the [learning reference](docs/learning.md).
- **Scientific reports:** CSV-backed plots and tables, BibTeX references,
  notebook execution and browser PDF printing.
- **Blogs and books:** search, tags, series, drafts, RSS, multi-chapter navigation
  and static GitHub Pages publishing.
- **Agent-friendly Markdown:** [AGENTS.md](AGENTS.md), [llms.txt](llms.txt) and
  [directive schema](docs/learning-directives.schema.json).

All code executes **at build time only**. Build only documents you trust:
executable cells, experiments and walkthroughs run with your permissions.
Browser-side exercises are formative practice, not secure graded assessments.

## Contributing

```bash
git submodule update --init src/feynman/editor
python -m pip install -e ".[demo,dev]"
python -m pytest
feynman check examples
```

The editor submodule is only required for `feynman draw`. Core rendering has
no new dependencies in v0.4. See the [full reference](docs/reference.md) for
front matter, all directives, caching, themes and deployment.

MIT license.
