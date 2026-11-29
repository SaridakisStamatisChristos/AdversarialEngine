# C4 — descriptive laboratory calibration

## Prior evidence

C3 head e75bf9548ed26da577e161a8760de594b88592bd passed eight workflows (46307300842, 46307300795, 46307300853, 46307300843, 46307300802, 46307300835, 46307300876, 46307300854). PR #8 merged at 003cdd4943bff462e0c556bd3cce8c1225c532ae.

## Contracts

- Fixed aggregate confusion tables: accuracy, sensitivity, specificity, false-positive rate, precision and false-negative rate use explicit denominators and exact rational rates. Zero denominators yield null rather than zero. Wilson intervals are marginal approximate intervals under independent fixed-sample Bernoulli assumptions; no simultaneous coverage or guarantee for dependent observations.
- Grouped forecasts use rational probabilities in [0,1], bounded denominator <= 10^12, nonnegative integer counts and <= 10,000 groups. Total count <= 10^12. Identical probability levels are merged before calibration.
- Brier score and grouped absolute calibration error use rational per-group arithmetic and floating-point final summation. Log loss uses natural logs and no arbitrary clipping. Impossible observed outcomes have infinite log loss, encoded as null with an explicit infinity flag. Empty input yields undefined scores and no infinity flag.
- Grouped error is a descriptive empirical measure, not an unbiased population calibration estimator. It is not compared across differing grouping schemes without qualification.
- Fixed fictional instrument examples only. No classifier training, threshold optimization, behavioral modeling, traffic generation or external target integration.
- Earlier APIs, reports and workflows are retained unchanged.

## Run

```sh
python -m adversarial_engine.calibration
python -m unittest discover -s tests -v
```

## Verification

Independent expanded-observation scoring oracle; exhaustive 81 small confusion tables; exact rates, denominator and interval checks, group permutation and merging, endpoint contradictions, empty inputs, malformed counts and bounded totals. CI exercises deterministic JSON and retains the report. New evidence pending exact-head CI.

C5 will consolidate C1–C4 reports without silently modifying the earlier B4 bundle format. No production certification is claimed.
