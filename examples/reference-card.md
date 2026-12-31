---
title: A compact API reference
subtitle: Use the specification theme for concise engineering documentation.
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/reference-card.md
style: spec
badges: [Stable]
version: "1.0"
date: 2026-12-25
tags: [authoring, documentation, python]
---

## moving_average

Return the average of the last `window` observations whenever a complete window
is available. The following is a small reference implementation.

```python {#lst-implementation}
def moving_average(values, window):
    if not isinstance(window, int) or isinstance(window, bool) or window < 1:
        raise ValueError("window must be a positive integer")
    return [
        sum(values[i:i + window]) / window
        for i in range(len(values) - window + 1)
    ]
```

{#tbl-parameters .compact caption="Function parameters."}
| Parameter | Type | Meaning |
| --- | --- | --- |
| values | sequence[float] | Input observations |
| window | int | Positive window size |

## Example

```python
moving_average([1, 2, 3, 4], 2)
# [1.5, 2.5, 3.5]
```

::: box {type=warning title="Edge cases"}
If the window is larger than the sequence, the function returns an empty list.
:::

@lst-implementation and @tbl-parameters illustrate cross-references within a
specification. [Back to the quickstart](getting-started.html).
