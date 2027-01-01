---
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/getting-started.md
title: Your first Feynman page
subtitle: Learn the essentials in one short, editable document.
date: 2026-12-31
tags: [getting-started, authoring]
featured: true
---

## 1. Write the idea

Imagine you are measuring the temperature of a room every morning. The three
measurements are 18, 20 and 22 degrees. What single number should represent them?

Feynman starts with ordinary Markdown: **emphasis**, lists, links and
[references](https://github.com/anilyesilkaya/feynman).

## 2. Add the mathematics

The arithmetic mean of the three readings is

$$
\bar{x}=\frac{18+20+22}{3}=20.
$$ (eq-mean)

You can refer to @eq-mean from anywhere in the article. Feynman numbers the
equation and converts LaTeX to native MathML at build time.

## 3. Show code and its output

A normal Python fence displays highlighted source:

```python
readings = [18, 20, 22]
mean = sum(readings) / len(readings)
```

To run code at build time, use a `{python}` fence. See the optional
[computational notebook](computational-notebook.html) for executable cells.

## 4. Give readers something to explore

:::: question {type=multiple-choice #q-outlier title="Predict the effect of an outlier"}
If a fourth reading is 40, how does the mean change?

- [ ] It stays at 20.
- [x] It increases.
- [ ] It decreases.

::: hint
Think about the sum and the number of readings.
:::

::: explanation
The sum becomes 100, and dividing by 4 gives 25.
:::
::::

::: box {type=info title="Try this yourself"}
Open the Markdown source for this article and change the measurements. Rebuild
the page to see the updated output.

```bash
feynman build examples/getting-started.md --inline --strict
```
:::

## What to explore next

- [Learn why the mean works](learn-the-mean.html): sliders, derivations and exercises.
- [Search a sorted array](binary-search.html): a recorded algorithm walkthrough.
- [Write a scientific report](scientific-report.html): CSV data, plots and citations.
- [Visualisation gallery](visualisation-gallery.html): reusable built-in demonstrations.
- [API reference](reference-card.html): a compact specification.
- [Probability from first principles](probability/contents.html): an interconnected book.
