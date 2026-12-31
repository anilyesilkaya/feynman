# Learning components (v0.4)

[Quickstart](../README.md) · [Full reference](reference.md) ·
[Machine-readable options](learning-directives.schema.json)

Learning components are written in Markdown and work in offline, standalone
HTML without additional install extras. All Python executes at build time.
Use four colons for an outer block containing three-colon child blocks.

## Algorithm walkthroughs

A walkthrough runs exactly one Python fence in an independent worker. Call
`record()` to capture intentional pedagogical checkpoints (not every Python
instruction). Code, array highlights, variables and narration then change
together as the reader scrubs through the snapshots.

````markdown
::: walkthrough {#walk-count title="Count the even numbers"}
```python
a = [1, 2, 3, 4]
count = 0
for i, value in enumerate(a):
    count += int(value % 2 == 0)
    record(variables={"count": count, "value": value},
           array=a, active=[i], note=f"Examined {value}.")
```
:::
````

Use `@walk-count` to reference the numbered walkthrough. Options:

- `line`: 1-based source line to highlight. Defaults to the line immediately
  before the call to `record`; provide it explicitly for complex calls.
- `variables`: mapping of string names to finite JSON-compatible values.
  Snapshot mutable containers at each call; NumPy objects need conversion to
  plain Python values.
- `note`: short plain-text explanation.
- `array`: optional list or tuple of up to 64 JSON-compatible entries.
- `active`: optional zero-based indices to highlight in the array.

Walkthroughs have a maximum of 256 frames, 500 lines, 64 KB source, 32
variables per frame, 16 KB per frame, 1 MB total serialized snapshot data
and 30 seconds build time. They use the existing execution cache and
`cache_inputs` rules. The initial frame and expandable full transcript are
readable without JavaScript.

**Trust boundary:** this is not a sandbox. Only run documents you trust;
the timeout and size limits are resource constraints, not isolation.

## Exercises

A question contains a Markdown prompt and exactly one nested explanation.
Optional hints are native expandable disclosures. The answer state is local
and not persisted. Answers are embedded in the generated HTML, so this is
formative learning, not secure assessment.

### Multiple choice

```markdown
:::: question {type=multiple-choice #q-converge title="Predict the outcome"}
Which value is the minimum of $w^2$?

- [ ] $w=2$
- [x] $w=0$
- [ ] $w=-2$

::: hint
Squares are nonnegative.
:::

::: explanation
Zero is the only value with zero squared error.
:::
::::
```

Use a flat list of 2–12 answers and exactly one `[x]`. An answer can contain
ordinary inline Markdown, including maths. The reader can check, retry or
reveal the answer without submitting anything to a server.

### Numeric

```markdown
:::: question {type=numeric answer=0.333333 tolerance=0.001 title="Calculate"}
What is $1/3$ to three decimal places?

::: explanation
The value is approximately $0.333$.
:::
::::
```

Answers and absolute tolerances must be finite. Tolerance defaults to zero;
a positive tolerance is recommended for approximate decimals.

### Prediction and programming

```markdown
:::: question {type=programming title="Write a function"}
Implement the arithmetic mean of a non-empty list.

::: explanation
Use `sum(values) / len(values)`.
:::
::::
```

The types `prediction` and `programming` offer a local response area and a
revealable explanation. They do not run or grade reader code. A teacher can
include a static solution fence and tests for readers to run locally.

Exercise IDs begin with `q-`, and references such as `@q-converge` are numbered.

## Progressive mathematics

Explain one mathematical transformation per step. Each step contains ordinary
Markdown, including inline/display equations, code and cross-references.

```markdown
:::: derivation {#der-mean title="Minimise the loss"}
::: derive-step {title="Start with the loss"}
$$
L(w)=(w-2)^2
$$
:::

::: derive-step {title="Differentiate"}
$$
L'(w)=2(w-2)
$$
:::

::: derive-step {title="Solve"}
Set the derivative to zero: $w=2$.
:::
::::
```

A derivation requires at least two steps. The first is shown initially when
JavaScript is enabled. The reader can reveal another step, show all, or reset.
All steps are available without JavaScript and in print. Derivation IDs use
`der-`, with references like `@der-mean`. Equations keep the normal numbering
and reference system. Explain individual mathematical terms with Markdown prose
or emphasis alongside the equation.

## Validation

```bash
feynman build my-article.md --inline --strict
feynman check --drafts
```

Invalid options, missing explanations, invalid choices, missing derivation
steps and failed walkthrough execution report source-located diagnostics.
A strict build refuses to publish when diagnostics are present. The browser
controls progressively enhance static HTML; no runtime framework is added.
