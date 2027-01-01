---
title: A visualisation gallery
subtitle: Copy these small examples when explaining patterns, signals or probability.
source_url: https://github.com/anilyesilkaya/feynman/blob/main/examples/visualisation-gallery.md
date: 2026-12-26
tags: [authoring, visualisation]
---

Feynman's built-in visualisations use the same step controls. They need no
Python execution. Drag the slider to jump to a step, or tap the arrows to move
one step at a time. Moving the slider pauses playback.

## A grid revealed by reading

In a causal attention mask, each position may attend to itself and positions
that precede it, but not to future positions. The drawing advances as you read.

:::: viz {type=grid rows=6 cols=6 pattern=causal scroll #viz-causal}
The allowed attention positions (the filled cells) form a lower triangle.

::: step {to=1}
The first token can only attend to itself.
:::

::: step {to=3}
The third token has access to the first three positions.
:::

::: step {to=6}
The sixth token has access to every position in the sequence.
:::
::::

## Radial sweep

::: viz {type=radial rings=4 spokes=16 #viz-radial}
Step through the angular positions of a radial scan.
:::

## A travelling wave

::: viz {type=wave amp=45 freq=2 #viz-wave}
Observe the phase shift of a periodic signal.
:::

## Fourier synthesis

::: viz {type=fourier target=square terms=9 #viz-fourier}
Adding more harmonics improves the approximation of a square wave.
:::

## A Galton board

::: viz {type=galton rows=8 balls=100 #viz-galton-gallery}
Repeated binary choices produce a distribution concentrated near the centre.
:::

[Back to the quickstart](getting-started.html).
