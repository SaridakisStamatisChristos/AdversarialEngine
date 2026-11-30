# D5 — robust statistics evidence closure

## Prior evidence

D2–D4 head 897be455c131fcce3590814227fb7f79b20243b8 passed twelve workflows, including robust estimation run 46318863735. PR #12 merged at 810189e996b208f33d600ab08e2ab2a591bf8704.

## Review and contracts

- D1's fixed-grid input bounds, exact rational outputs and raw MAD convention are unchanged. D2 retains integer trimming and balanced consecutive block semantics; median-of-means is order-dependent. D3 retains exactly-deleted-sample enclosures, not population or confidence bounds. D4 remains a fixed fictional descriptive benchmark.
- Independent algorithmic test path: represent samples as integer millionth-unit ticks, calculate central order statistics, doubled absolute deviations, explicit interpolation weights, block sums and exhaustive retained combinations. Include maximum allowed magnitudes, adjacent ticks, signs, duplicates and fractional values. Include a witness that consecutive-block median-of-means is not permutation invariant.
- The review found no reason to revise those contracts. The new tests are independently formulated oracles, not an independent human audit. New execution is not yet observed.
- Separate versioned robust evidence file combines D1 and D4 diagnostics, member SHA-256, runtime and engine metadata. Canonical encoding and exact local replay required. Reject oversized files, malformed/duplicate JSON, unexpected fields, wrong hashes, recomputed-hash alterations and unsupported schema.
- Exclusive creation; no silent overwrite. Interrupted writes can leave partial files which verification rejects. No hostile concurrent filesystem writer supported.
- Unsigned evidence does not establish historical origin, external validity, or universal estimator superiority. Same-runtime replay only. B4 and C5 formats unchanged.
- Offline generic measurement statistics only; no external traffic, targeting or behavioral simulation.

## Run

    python -m adversarial_engine.robust_suite build robust-evidence.json
    python -m adversarial_engine.robust_suite verify robust-evidence.json
    python -m unittest discover -s tests -v

## Evidence ledger

D1–D4 prior exact-head CI: VERIFIED. D5 code and test fixtures: committed candidate; execution pending. Production readiness, native equivalence and performance: UNVERIFIED. Next campaign E should first implement a bounded native fixed-grid numerical reference with explicit integer overflow checks and cross-language differential tests, before making performance claims. No production certification follows from this consolidation.
