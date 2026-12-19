---
title: How much SNR is enough?
subtitle: Use a block error rate sweep to choose an operating point.
tags: [wireless, simulation]
---

## Find the first passing point

Suppose a receiver must lose fewer than one block in a hundred.
For each signal-to-noise ratio (SNR), estimate the block error rate
by dividing the number of decoding failures by the number of blocks sent.

$$
\widehat{\mathrm{BLER}} = \frac{N_{\mathrm{errors}}}{N_{\mathrm{blocks}}}
$$

In @tbl-sweep, sort by BLER and look for the lowest SNR
with an observed error rate below $0.01$.

{#tbl-sweep .sortable .striped caption="Illustrative receiver sweep with 10,000 blocks per SNR."}
:::csv data/bler.csv

## Interpret the result

At 4 dB, 198 blocks failed (1.98%). At 6 dB, only 12 failed (0.12%).
**6 dB is the first tested point that passes.** Try 5 dB next to narrow
the interval.

:::box {type=info title="What does zero mean?"}
At 8 dB the receiver decoded every block in this sample. A longer run
could still reveal errors. Report the sample size alongside the rate.
:::
