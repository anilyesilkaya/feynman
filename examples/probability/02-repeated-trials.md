---
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/probability/02-repeated-trials.md
title: Repeated independent trials
order: 2
style: book
tags: [probability]
---

## From one event to many {#sec-repeated}

Recall @eq-even. A fair binary experiment has success probability $1/2$.

::: viz {type=galton rows=8 balls=100 #viz-galton}
A Galton board models repeated left/right choices. Step through the outcomes
and observe how the centre becomes more populated.
:::

The distribution tends to concentrate around the expected number of successes.

## Connect the concepts

The probability of two successes in two independent fair trials is
$(1/2)^2=1/4$.

:::: question {type=multiple-choice title="What changes with three trials?"}
What is the probability of all three trials succeeding?

- [ ] $1/2$
- [ ] $1/4$
- [x] $1/8$

::: explanation
Multiply $1/2$ three times because the trials are independent.
:::
::::
