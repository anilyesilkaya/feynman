---
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/computational-notebook.md
title: Turn Python calculations into a page
subtitle: A small reproducible notebook with captured output and a chart.
date: 2026-12-27
tags: [python, notebooks, authoring]
---

## Calculate

Install the optional notebook and plotting support once:

```bash
python -m pip install -e ".[demo]"
```

A normal `python` code fence shows source only. A `{python}` fence
executes at build time and includes its output in the article.

```{python}
samples = [18, 20, 22]
estimate = sum(samples) / len(samples)
print(f"Mean: {estimate:.1f} °C")
```

## Plot

The next cell runs in the same kernel, so it can reuse the values from above.

```{python}
#| label: fig-readings
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(4, 2.8))
ax.plot(range(1, len(samples) + 1), samples, "o-", label="Readings")
ax.axhline(estimate, linestyle="--", label="Mean")
ax.set(xlabel="Reading", ylabel="Temperature (°C)", xticks=[1, 2, 3])
ax.legend(fontsize=11)
fig.tight_layout()
plt.show()
```

@fig-readings is generated when the page is built, not in the reader's browser.

[Back to the quickstart](getting-started.html)
