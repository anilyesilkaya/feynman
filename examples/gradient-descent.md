---
title: How far should a gradient step go?
subtitle: A single weight is enough to see why learning can be slow, get stuck or blow up.
kicker: Optimisation from first principles
authors: The feynman project
date: 2026-12-16
tags: [mathematics, machine learning, optimisation]
featured: true
series: Learning from first principles
---

## Start with one mistake

Imagine a sensor with a constant bias $w$. With the input disconnected, it
should read zero. If it reads $2$, the squared error is $4$. If it reads
$-2$, the error is still $4$. Our loss is simply

$$
L(w) = w^2.
$$

We can see the answer. The best bias is zero. Let's use that fact to test
an algorithm we will need when we *cannot* see the answer.

## Predict the next reading

In @exp-gradient, the blue curve is the loss. The green dot is where we
start and the red line joins eight consecutive updates. Each pair below
the graph gives the weight and its squared error, $(w,L(w))$. Keep
$w=2$ and try three learning rates. Which gets to zero first?

- Set **alpha** to **0.1** and watch the steps get shorter.
- Try **0.5**. Now move the starting weight. Does the answer change?
- At **1** the weight keeps changing, yet the loss stays the same.
  Nudge the learning rate one step higher.

::: experiment {#exp-gradient title="One weight, eight gradient steps"}
```python
alpha = slider(0, 1.05, step=0.05, default=0.2)
w = slider(-2.5, 2.5, step=0.25, default=2)

x = [i / 20 for i in range(-110, 111)]
plot(x, [v**2 for v in x], label="Squared error")

weights = [w]
for _ in range(8):
    w = w - alpha * 2 * w
    weights.append(w)

plot(weights, [v**2 for v in weights], label="Updates")
point(weights[0], weights[0]**2, label="Start")
point(w, w**2, label="End")
```
:::

## Where does the half come from?

Increasing $w$ by a small amount $h$ changes the loss by
$(w+h)^2-w^2=2wh+h^2$. Divide by $h$ and let $h$ approach zero.
The slope is $2w$. A gradient step subtracts a fraction $\alpha$ of it.

$$
w_{t+1}=w_t-\alpha(2w_t)=(1-2\alpha)w_t.
$$

The entire experiment is hidden in that last factor. When $\alpha=0.5$
the factor is zero. When $\alpha=1$ the factor is $-1$, so every step
flips the sign. For any nonzero starting weight, convergence requires
$|1-2\alpha|<1$, or $0<\alpha<1$.

## Implement it

```python
def calibrate(w, alpha, steps=8):
    for _ in range(steps):
        w -= alpha * (2 * w)
    return w

assert calibrate(2, 0.5) == 0
assert calibrate(2, 1, steps=1) == -2
```

**One last prediction.** Replace the loss with $3w^2$. The minimum is
unchanged. What learning rate now reaches it in one step?

<details><summary>Check your answer</summary>

The slope becomes $6w$. The update multiplies the weight by $1-6\alpha$,
so the one-step learning rate is $1/6$. The curvature changed the answer.

</details>
