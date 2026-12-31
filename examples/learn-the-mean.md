---
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/learn-the-mean.md
title: Why does the mean minimise squared error?
subtitle: Discover an estimator before deriving it.
date: 2026-12-30
tags: [mathematics, optimisation, interactive]
series: Learning from first principles
---

## Start with the problem

Three sensors read 1, 3 and 8. Choose a single estimate $w$ that represents them.
One way to evaluate your choice is to sum the squared errors:

$$
L(w)=(w-1)^2+(w-3)^2+(w-8)^2.
$$

## Experiment before doing algebra

::: experiment {#exp-mean title="Drag the estimate"}
```python
w = slider(0, 9, step=0.25, default=1)
values = [1, 3, 8]
xs = [i / 20 for i in range(181)]
def loss(x):
    return sum((x - v)**2 for v in values)
plot(xs, [loss(x) for x in xs], label="Squared error")
point(w, loss(w), label="Your estimate")
```
:::

Move the estimate in @exp-mean until the total error is as small as possible.

:::: question {type=numeric answer=4 tolerance=0.05 #q-estimate title="Find the optimum"}
What estimate minimises the squared error?

::: hint
Find the lowest point of the curve.
:::

::: explanation
The arithmetic mean is $(1+3+8)/3=4$.
:::
::::

## Derive the answer

:::: derivation {#der-mean title="From loss to the arithmetic mean"}
::: derive-step {title="Define the loss"}
For $N$ readings, the sum of squared errors is

$$
L(w)=\sum_{i=1}^{N}(w-x_i)^2.
$$
:::

::: derive-step {title="Differentiate"}
The derivative tells us how the loss changes when we move $w$.

$$
L'(w)=2\sum_{i=1}^{N}(w-x_i).
$$
:::

::: derive-step {title="Set the slope to zero"}
At a stationary point,

$$
0=2Nw-2\sum_{i=1}^{N}x_i.
$$
:::

::: derive-step {title="Solve and verify"}
Rearrange:

$$
w^*=\frac{1}{N}\sum_{i=1}^{N}x_i.
$$ (eq-optimum)

The second derivative is $2N>0$, so this is the unique minimum for $N\geq 1$.
:::
::::

## Transfer the idea

:::: question {type=prediction title="Change the loss"}
What if we minimise absolute error rather than squared error? Predict the
best estimate for the same readings.

::: explanation
The median, 3, minimises the sum of absolute errors. Large outliers therefore
affect it less than they affect the mean.
:::
::::

[Back to the quickstart](getting-started.html)
