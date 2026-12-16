---
title: Where does the mean come from?
subtitle: Change one measurement and watch the minimum of the loss move.
kicker: Estimation from first principles
authors: The feynman project
date: 2026-12-15
tags: [mathematics, estimation]
series: Learning from first principles
---

## Three readings, one answer

A sensor gives us three readings, $1$, $2$ and $6$. We want to replace
them with one number $w$. The middle reading is $2$. The average is $3$.
Which one is better?

We need to decide how to measure a mistake. Suppose we pay for its square.
Choosing $2$ costs $1+0+16=17$. Choosing $3$ costs $4+1+9=14$.

## Move one measurement

In @exp-mean, move the third reading from $6$ to $9$. Before you do,
predict how far the minimum will move. The horizontal axis shows the
candidate $w$ and the vertical axis shows the total squared error.

::: experiment {#exp-mean title="How much influence does one sample have?"}
```python
reading = slider(0, 9, step=0.5, default=6)
samples = [1, 2, reading]

def loss(w):
    return sum((w - y)**2 for y in samples)

x = [i / 30 for i in range(181)]
plot(x, [loss(w) for w in x], label="Total squared error")
best = sum(samples) / len(samples)
point(best, loss(best), label="Minimum")
```
:::

## Find the minimum

Call the last reading $r$. The loss and its derivative are

$$
L(w)=(w-1)^2+(w-2)^2+(w-r)^2,
$$

$$
L'(w)=6w-2(1+2+r).
$$

The derivative vanishes at $w=(1+2+r)/3$. The second derivative
is $6$, so this is a minimum. Increasing one reading by three moves the
minimum by exactly one. For $n$ equally weighted readings, the same
argument gives the sample mean.

## Try it in Python

```python
def estimate(readings):
    return sum(readings) / len(readings)

assert estimate([1, 2, 6]) == 3
assert estimate([1, 2, 9]) == 4
```

What if we pay for the absolute error instead? Calculate the cost at $2$
and $3$ again. Which estimate would you choose now?
