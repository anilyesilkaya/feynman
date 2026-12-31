# Feynman authoring and development

Feynman compiles trusted Markdown into static HTML. Preserve plain Markdown,
Python-native authoring, no required browser framework or backend, offline
standalone output, and support for both light and dark themes.

## For authors and coding agents

1. Read [README.md](README.md), [docs/reference.md](docs/reference.md) and
   [docs/learning.md](docs/learning.md). Use real examples in `examples/`;
   do not invent unsupported directives or option names.
2. Use YAML front matter with a title, optional subtitle and tags. Start at
   `##` for article sections. Write direct educational prose: motivation,
   simple worked example, experiment or prediction, then explanation.
3. Use `$...$` and `$$...$$` for native MathML, `python` fences for shown
   code, and `{python}` only for code that must execute at build time.
4. Prefer named, typed IDs (`eq-`, `fig-`, `viz-`, `exp-`, `lst-`, `tbl-`,
   `sec-`, `walk-`, `q-`, `der-`) and `@id` references. Each ID is unique.
5. Use outer four-colon containers for nested steps, hints and explanations.
   Read the [learning directive schema](docs/learning-directives.schema.json).
   Keep all calculations deterministic; declare local cache inputs.
6. Make exercises useful without JavaScript. Include an explanation, and
   make clear when a programming exercise is not auto-graded.
7. Think about accessibility: descriptive captions, readable contrast, clear
   units, meaningful labels, and test narrow as well as desktop layouts.
8. Validate with `feynman build article.md --inline --strict` or
   `feynman check --drafts`. Read all diagnostics and correct the source.
   Preview interactive behavior before publishing. Never execute untrusted
   Markdown or publish secrets, private data, or hidden credentials.

## For project contributors

- Install `python -m pip install -e ".[demo,dev]"` and run `python -m pytest`.
- All authoring directives belong in the parser/renderer pipeline; keep
  browser logic in `src/feynman/assets/feynman.js` and style with existing
  theme tokens. Validate author input before rendering.
- Add regression tests for strict diagnostics, static fallback, escaping,
  references and book/collection builds. Test interactive controls in a
  browser where available.
- Keep public examples newcomer-focused. Legacy integration fixtures live in
  `tests/fixtures/examples/`, not the published example collection.
