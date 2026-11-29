# B3 — fixed aggregate defensive diagnostics

## Prior evidence

B2 head 232b661244970dd92f371f3d00e80ac25d53be3b passed Actions runs 46303646751, 46303646699 and 46303646689. PR #3 merged at b15ecd2cefd00a144bc901d9a7738be648b35219. Earlier code and CI are preserved.

## Contracts

- Fixed mathematical count vectors, not modeled users or network traffic. Nine equal-size measurement channels with deterministic offsets. A single predetermined measurement fault inverts the first channel's counts; no configurable attack search.
- Compare pooled and cohort-median estimation against identical counts. Grade-derived reference rates are constructed test truth, not empirical relevance-to-feedback estimates.
- Measure absolute calibration error and estimator shift over all documents, including queries without relevant documents. Ranking metrics are undefined for such queries and excluded explicitly. Query macro averages are equally weighted within each collection.
- Report clean and faulted conditions, counts and corpus digest. No tuning on holdout fixtures, no external effectiveness claims.
- The fixed diagnostic preserves grade ordering in both estimators; it therefore tests calibration sensitivity rather than demonstrating ranking degradation. A zero ranking difference is a valid result, not a reason to tune the fault.
- The fixtures have no sampling uncertainty; do not attach confidence intervals to deterministic diagnostics. No universal robustness claim.

## Run

```sh
python -m adversarial_engine.defensive --k 5 --output defensive.json
python -m unittest discover -s tests -v
```

B3 checks use an independently calculated one-document case, exact count conservation, grade monotonicity for this fixture, replay, stable document order, undefined ranking semantics and invalid cutoffs. The CLI produces a local report without overwriting existing evidence. Existing A/B1/B2 gates are unchanged.

## Evidence

B3 implementation submitted for exact-head CI. Until CI completes, implementation and test presence are not execution proof. These three small authored corpora are diagnostic fixtures, not a blinded external benchmark. No live search, traffic generation, evasion or external target integrations. No production-readiness or SOTA certification. Rollback by reverting the PR merge; no migration.
