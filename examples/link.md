---
title: What does 2 dB buy us?
subtitle: Compare two illustrative receivers at the same block error rate.
bibliography: link.bib
---

## Compare at a fixed error rate

An operating point pairs a signal-to-noise ratio with an error probability.
For background on communication over noisy channels, see [@shannon1948].
Here each point represents 10,000 transmitted blocks.

$$
\widehat{\mathrm{BLER}} = \frac{N_{\mathrm{errors}}}{N_{\mathrm{blocks}}}
$$

```{plot}
csv: data/link.csv
x: SNR (dB)
y: [Baseline, Candidate]
yscale: log
caption: "**Figure 1.** Block error rate versus SNR. Each vertical decade represents a tenfold change."
```

At a BLER of $0.01$, the candidate needs **4 dB** and the baseline
needs **6 dB**. The difference is 2 dB at this operating point.
These synthetic samples illustrate how to read the graph.
