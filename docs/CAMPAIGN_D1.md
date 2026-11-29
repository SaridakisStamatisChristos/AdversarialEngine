# D1 — robust descriptive statistics

## Prior evidence

C5 head 3837e2355128bd11d8f7cf0e7cc1355c0490eacc passed all ten workflows. PR #10 merged at 561d86a785294c1e9be1b5e7b1428ae663ff9243. Existing modules and workflows are retained.

## Contract

- Nonempty samples of at most 100,000 integers or Fraction values, absolute magnitude <= 10^12, on a fixed millionth-unit grid. Reject floats, booleans and non-grid values rather than silently round.
- Arithmetic mean, median (midpoint convention for even samples), raw median absolute deviation (no normal-consistency scaling), type-7 interpolated quantile and interquartile range return exact rational values. Quantile probabilities must be exact fractions with denominator <= 10^6.
- Singleton dispersion is zero. Empty samples are invalid; there is no imputation.
- Fixed grid bounds denominator growth; sorting costs O(n log n) comparisons. Exact rational arithmetic is not a constant-time guarantee. JSON uses exact numerator/denominator strings plus rounded approximation.
- Descriptive laboratory diagnostics only: no classifier, behavioral modeling, target ranking optimization, traffic generation or external integrations.
- No changes to previous public interfaces or evidence formats.

## Verification

Independent standard-library median and inclusive quartile checks, exhaustive 3,905 samples over five integer values (length 1–5), exact mean oracle, permutation and translation invariance, singleton and large-count boundaries, malformed input, deterministic report. CI preserves prior gates and archives the new report. Execution pending exact-head CI.

## Run

```sh
python -m adversarial_engine.robust
python -m unittest discover -s tests -v
```

The fixed examples demonstrate descriptive estimator behavior, not a population guarantee or real-world ranking outcome. Production certification remains out of scope for this stage. Revert the PR to roll back; no persistent migration.
