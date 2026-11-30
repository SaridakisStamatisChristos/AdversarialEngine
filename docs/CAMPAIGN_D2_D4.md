# D2–D4 — robust estimation and fixed mathematical diagnostics

## Prior evidence

D1 head 7260a47a1f6ebccdda0a66b415f4f14e56250812 passed all eleven workflows. PR #11 merged at 6b044a93ec1b864d1c7539bc266f66757e9befb1. Existing code, interfaces and gates remain unchanged.

## D2 contract

Reuse D1's bounded fixed-grid exact input contract. A trimmed mean removes exactly t values per tail; Winsorization clamps both tails at the retained extrema. Require 0 <= 2t < n. Median-of-means uses consecutive balanced blocks, with earlier blocks receiving the remainder. Require 1 <= blocks <= n. Return exact rational estimates. Median-of-means depends on input order; no permutation invariance or independent-block guarantee is asserted. Arbitrary rational denominators in intermediate block means may increase arithmetic cost. No automated partition optimization.

## D3 contract and proofs

For sorted observations x[0..n-1], delete exactly d observations, 0 <= d < n. The jth retained order statistic has original index between j and j+d: at most d earlier observations were deleted. The median of m=n-d retained observations averages order statistics j=(m-1)//2 and k=m//2. Therefore its attainable lower and upper extrema are (x[j]+x[k])/2 and (x[j+d]+x[k+d])/2. Deleting the largest d or smallest d values attains each endpoint. The retained mean is bounded by the means of the smallest and largest m observations, since every retained order statistic lies between those corresponding order statistics. Both endpoints are attainable.

If strictly more than half of supplied observations lie in a closed interval, both middle order statistics (or the sole middle statistic) lie inside that interval: fewer than half lie outside, and neither side alone can reach either central position. Their midpoint lies in the interval as well. This is a conditional deterministic statement, not an inference about unknown true values.

These enclosures concern deletion of recorded measurements, not replacement or hidden populations, and are not confidence intervals. No general statistical breakdown guarantee is claimed.

## D4 contract

Five frozen fictional instrument examples, five estimators, one fixed parameter configuration. Compare absolute deviations from separately specified illustrative reference values. Include a systematic-offset case so robust estimators are not presented as correcting all faults. No adaptive fault selection, parameter search, real-world behavior, external targeting, ranking manipulation or traffic generation. Results do not establish population generalization or estimator superiority.

## Verification

Independent expanded-tail and block-partition oracles; exhaustive small retained subsets; majority-premise and median implication checks; malformed input and resource boundaries; exact benchmark arithmetic and repeatable JSON. Earlier tests remain in the full matrix. New CI retains the report artifact. Pending exact-head execution.

## Run

    python -m adversarial_engine.robust_benchmark
    python -m unittest discover -s tests -v

D5 will consolidate D1–D4 evidence and perform independent repair/verification before native acceleration. Rollback by reverting the PR. No production certification is claimed.
