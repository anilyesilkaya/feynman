---
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/scientific-report.md
title: "A reproducible measurement report"
subtitle: Present results, source data and references in a paper-style article.
style: article
authors: Feynman examples
date: 2026-12-28
tags: [science, data, publishing]
bibliography: report.bib
abstract: This illustrative report demonstrates how an engineer can publish experimental data with an interactive figure, an accessible table and a bibliography.
---

## Method

Two illustrative estimators, Baseline and Improved, were evaluated over
increasing sample counts. The numbers are synthetic and are not evidence of
real-world performance. Exploratory data analysis is discussed by
Tukey [@tukey1977].

## Results

{#tbl-results .sortable .striped caption="Illustrative mean absolute error."}
:::csv data/measurements.csv

The plot below uses the same CSV file as @tbl-results. Tap a point or hover
over it to read its value. Zoom in with **+**. On a touchscreen, select **Pan**
to move the plot and tap it again to resume scrolling. Expand **Data** to
compare exact values.

```{plot}
csv: data/measurements.csv
x: Samples
y: [Baseline, Improved]
xscale: log
yscale: log
caption: "Mean absolute error for two illustrative estimators."
```

## Illustrating a process

::: figure {src=figures/pipeline.svg theme=auto #fig-pipeline}
A measurement workflow, from acquisition to an estimate and its evaluation.
:::

The pipeline in @fig-pipeline is an SVG file embedded directly in the output.

## Reproduce the document

Change `data/measurements.csv`, then run:

```bash
feynman build examples/scientific-report.md --inline --strict
```

The resulting report is self-contained and can be printed as PDF from the
browser. [Back to the quickstart](getting-started.html).
