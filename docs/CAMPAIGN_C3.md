# C3 — aggregate measurement quality

## Prior evidence

C2 exact head f0e2b89bfa679eedc1c92a17a06ef2cc09fc23f1 passed all seven workflows (runs 46306264049, 46306264037, 46306264021, 46306263982, 46306264007, 46306264042 and 46306264030). PR #7 merged at 27edbdfcd32f93e9a7589eec321dd6d7ecdbe745.

## Contracts

- Compare aggregate counts on the same explicit finite category universe, independent of input category order. Reject duplicate, invalid or incompatible categories. Maximum 10,000 categories and 10^12 total counts per measurement.
- Missing observations are counted separately; missing fraction uses all observations and is undefined for empty batches. Entropy and distribution distances use observed counts only and are undefined when either required observed sample is empty.
- Exact rational total variation and missing-fraction changes; C1 Jensen-Shannon and Hellinger distances use validated binary64 probabilities. No significance, causality or population inference is claimed.
- Fixed fictional instrument diagnostics only. No detector thresholds, user behavioral features, external services, traffic generation or adaptive population optimization.
- Existing APIs, suite schema and workflows remain unchanged. The new module is standalone pending C5 consolidation.

## Run

```sh
python -m adversarial_engine.quality
python -m unittest discover -s tests -v
```

## Verification

Independent exact binary-category oracle, exhaustive small count grid, disjoint and identical distributions, category permutation, missing and empty batches, large-count precision, validation, finite JSON and deterministic replay. CI archives the diagnostic report. New verification pending exact-head CI.

## Limitations

Observed-only proportions can be biased by nonrandom missingness. The report does not reconstruct missing values or infer a true underlying distribution. The fixed examples are not empirical observations. No production certification is claimed. Revert the PR to roll back; there is no data migration.
