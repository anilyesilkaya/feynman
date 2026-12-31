---
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/binary-search.md
title: Binary search, one decision at a time
subtitle: Follow code, loop variables and the actual array state together.
date: 2026-12-29
tags: [algorithms, python, interactive]
series: Learning from first principles
---

## The question

We have a sorted list of nine numbers. Where is 15? Instead of looking at each
number, we can use the ordering to eliminate half the remaining candidates.

:::: question {type=multiple-choice title="Predict the first move"}
If the middle element is 9 and our target is 15, what can we rule out?

- [x] The elements at or to the left of 9.
- [ ] All elements to the right of 9.
- [ ] Nothing, because 15 is not the middle element.

::: explanation
Everything on the left is at most 9, so none of it can equal 15.
:::
::::

## Follow the actual algorithm

Use Previous, Next or the slider to step through @walk-search. The highlighted
array item is the current midpoint. Each snapshot is generated from the
Python execution at build time, not a hand-written simulation.

::: walkthrough {#walk-search title="Search for 15"}
```python
a = [1, 3, 5, 7, 9, 11, 13, 15, 17]
target = 15
lo, hi = 0, len(a) - 1
record(variables={"lo": lo, "hi": hi}, array=a, note="Start with all candidates.")
while lo <= hi:
    mid = (lo + hi) // 2
    record(variables={"lo": lo, "hi": hi, "mid": mid},
           array=a, active=[mid], note=f"Compare {a[mid]} with {target}.")
    if a[mid] == target:
        result = mid
        record(variables={"result": result}, array=a, active=[mid], note="Found the target.")
        break
    if a[mid] < target:
        lo = mid + 1
    else:
        hi = mid - 1
```
:::

Each comparison cuts down the candidate interval. A list of length $N$ needs
at most $\lfloor\log_2 N\rfloor+1$ comparisons for $N\geq 1$.

## Implement it yourself

:::: question {type=programming title="Handle an absent target"}
Write a function that returns the index if a target is present, or -1 if it
is absent. Try it against an empty list as well.

::: hint
The loop ends when the candidate interval is empty.
:::

::: explanation
```python
def binary_search(a, target):
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == target:
            return mid
        if a[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

assert binary_search([1, 3, 7], 7) == 2
assert binary_search([], 7) == -1
```
Run the function locally to test your own solution.
:::
::::

[Back to the quickstart](getting-started.html)
