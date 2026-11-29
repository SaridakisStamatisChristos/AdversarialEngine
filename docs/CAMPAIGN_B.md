# Campaign B1: replicated scientific evaluation

## Verified prior evidence
PR #1 merged at b54c51ea17f020cc2920fa542eb09cc3c81fa319.
Exact PR head 36ce1ac88a71ec12807c9873e964926464b512fc passed GitHub Actions run 46301635097: all six Linux/Windows Python 3.11–3.13 matrix jobs and the million-observation scale job succeeded.

## B1 contracts
- Preserve the original fixed fictional corpus, fixed label-fault model and reference CLI without semantic changes.
- Compare estimators on identical per-replicate observations; sample independent deterministic seed streams; report all replicate results.
- Estimate signed clean-minus-corrupted ranking loss and pooled-minus-median loss reduction. Negative values are permitted; never report absolute loss as signed loss.
- Report descriptive sample SD and exploratory percentile bootstrap intervals across replicates. Small samples and discrete metrics can yield misleading intervals; no coverage guarantee, causal or external effectiveness claims.
- Limit total observations to ten million and replicate count to 200. No external traffic or browser configuration.
- Preserve all A tests. B1 tests cover independent arithmetic, replay, invalid bounds, bootstrap degeneracy and paired comparisons.

## Run
python -m adversarial_engine.evaluation --sessions 10000 --replicates 20 --seed 42 --output replicated.json

Use a fresh output filename for each experiment. Seed and replicate results are recorded. The fixed corpus is not an independent corpus holdout; only Monte Carlo variation is measured. Future B2 will broaden defensive evaluation using fictional corpora and independent relevance fixtures. No adaptive attack search or live-service model is in scope.

## Evidence
B1 implementation submitted for CI; no new execution results claimed before the exact PR checks complete.
