# C1 — finite-distribution information theory

## Prior evidence
B4 head 8bcc0cdbfa7b4dc4b10736a641e4c9bc860b3a7c passed Actions runs 46304294655, 46304294663, 46304294657, 46304294659 and 46304294665. PR #5 merged at d9c8318a9655b61f1f822d24a8a2dc89a2d834a0. All preceding code and verification workflows are preserved.

## Contracts
- Finite discrete vectors, length 1–100,000, nonnegative cells <=1, mass within absolute 1e-12 of one. Reject booleans, nonfinite values, invalid types, and mismatched dimensions. Normalize accepted rounding-level mass deviations.
- Shannon entropy, directional KL and symmetric equal-weight Jensen-Shannon divergence in bits; Hellinger distance (square-root convention) and total variation in [0,1].
- Zero mass contributes zero to ordinary entropy; positive p mass with zero q mass makes KL infinite. JSON uses null plus an explicit infinity flag.
- Generalized KL cell = x ln(x/y) - x + y. Summing recovers KL for normalized vectors. Near equality use the convergent Taylor series through degree 19 for |(x-y)/y| <= 1/8; omitted terms are below binary64 relative rounding scale for ordinary normal inputs. Absolute underflow remains possible for subnormal contributions.
- Avoid computing x/y directly for extreme ratios. No exact real arithmetic guarantee; results are binary64 approximations. Clamp tiny rounding excursions at theoretical bounds. O(n) time and O(n) working memory.
- These are generic mathematical quantities, not estimates of classifier performance or proprietary systems. No adaptive population optimization, external data collection or traffic generation.

## Verification
Independent high-precision Decimal oracle for near-equal KL; analytic endpoints and overlap; exhaustive 2,025 pairs on an eighth-grid of three-cell distributions; symmetry, entropy identity and Hellinger/TV bounds; extreme subnormal support and malformed input. CI checks deterministic finite JSON output. All new execution evidence pending exact-head CI.

## Run
```sh
python -m adversarial_engine.information
python -m unittest discover -s tests -v
```

The previous four-report suite retains its schema. C1 is a separate mathematical module until Campaign C consolidation. Rollback by reverting the PR; no persistent migration.
