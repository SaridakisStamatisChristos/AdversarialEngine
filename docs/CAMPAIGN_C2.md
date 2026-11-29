# C2 — statistical inference primitives

## Prior evidence

C1 head f63b111cd0adcb2d33ce90496f7951a55f3282ef passed all six workflow runs: 46305918398, 46305918350, 46305918408, 46305918429, 46305918367, 46305918412. PR #6 merged at 5ad1ff07358dc5bd1c70b887546ed8c932780352. All earlier code and workflows are retained.

## Contracts

- Exact rational binomial test for a fair Bernoulli null, with inclusive one-sided tails and capped doubled smaller tail for two-sided tests; n <= 2048. Paired sign test conditions on nonzero independent pairs; ties are excluded and zero informative pairs produce p=1.
- Fisher exact 2x2 test uses fixed margins, probability-ordering two-sided p-value, exact integer weights and n <= 512. Degenerate margins produce p=1.
- Wilson interval for independent fixed-size Bernoulli observations is approximate, not exact coverage; n=0 yields [0,1]. Hoeffding interval for independent bounded [0,1] observations is conservative under its assumptions. No optional stopping guarantee.
- Holm adjustment controls familywise error when marginal p-values are valid for their respective nulls. Hypothesis family must be defined independently of results. Exact rational ordering and adjustment; binary64 input floats use their exact binary value. At most 10,000 p-values.
- Confidence, effect size and significance are distinct. These APIs do not infer causation, authenticity, real-world detection rates or service-specific properties.
- Results use bounded exact integer/rational calculations where specified and binary64 approximations for intervals. Exact probabilities are represented by decimal strings for numerator/denominator, with optional rounded approximation. No external dependencies.

## Verification

Independent exhaustive enumeration of Bernoulli outcomes through n=8 and fixed-margin subsets through n=8; analytic endpoints, symmetry, published-style 2x2 example, multiple-comparison ties, extreme counts and invalid input tests. CI verifies repeatable example output. Pending exact-head CI evidence.

## Run

```sh
python -m adversarial_engine.inference
python -m unittest discover -s tests -v
```

This module is a standalone mathematical library with fixed illustrations; no changes to the earlier bundle schema or experiment semantics. No external service integration, behavioral modeling or attack optimization. C3 will focus on descriptive quality diagnostics for fixed aggregate laboratory data. No production certification is claimed.
