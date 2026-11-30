# Mathematical reference

This guide distinguishes exact rational computation, approximate binary64 diagnostics and conditional scientific interpretation. Original implementation contracts remain canonical.

## Fictional paired research

The reference corpus contains six topics, 24 fictional documents, six queries and nine abstract measurement cohorts. Relevance labels are fixed. Baseline BM25 uses term-frequency saturation and document-length normalization; ties are deterministic. Retrieval quality uses normalized discounted cumulative gain and top-one relevance.

For ordered relevance grades r_i, DCG at cutoff k is the sum of (2^r_i − 1)/log₂(i+2) over zero-based rank positions. NDCG divides this by ideal DCG. In the reference core a zero ideal returns zero; the separate frozen corpus benchmark excludes no-relevant queries from its macro average and returns null for those metrics.

Paired diagnostics compare the same fictional aggregate observations under clean and one fixed non-targeted label fault. Beta(1,1) smoothing produces pooled estimates and medians of nonempty cohort posterior means. Assumptions of independent observations and comparable cohorts are explicit; the experiment does not identify real user behavior or proprietary ranking rules. The deterministic B3 fixture preserves grade order by construction and is principally a calibration-sensitivity diagnostic.

## Information theory

| Function | Meaning | Contract |
|---|---|---|
| entropy | −Σ p log₂ p | zero-mass terms contribute zero |
| kl_divergence | Σ p log₂(p/q) | infinite if p has support outside q |
| js_divergence | mean KL to midpoint distribution | symmetric, bounded in bits |
| hellinger_distance | square-root distribution distance | symmetric, bounded by one |
| total_variation | ½ Σ abs(p−q) | bounded by one |

Probability vectors are finite, matching, nonempty and normalized within documented mass tolerance 1e-12; at most 100,000 cells. Near-equal KL terms use stable arithmetic. Binary64 rounding and subnormal underflow remain possible. Equal-prior optimal binary classification accuracy for two known distributions equals (1+TV)/2; this theoretical identity is not a trained classifier or detection measurement.

## Finite-sample inference

- Fair binomial: exact probability ordering for a fixed number of independent Bernoulli(1/2) trials; at most 2,048 trials.
- Paired sign test: exact fair-binomial test on nonzero independent pair signs; ties excluded by caller.
- Fisher exact: fixed margins, probability-ordering two-sided convention; total at most 512.
- Wilson interval: approximate binomial proportion coverage.
- Hoeffding interval: conservative fixed-sample interval for independent bounded measurements.
- Holm adjustment: exact rational monotonic step-down correction, at most 10,000 hypotheses.

No causal inference, optional-stopping correction or population validity is implied. Replicated paired bootstrap intervals summarize the specified simulation, not external service effects.

## Aggregate quality and calibration

Quality comparison aligns category identities, separates missingness from observed distribution, and computes exact total variation of observed counts where defined. No missing-value reconstruction. Empty observed samples do not produce invented divergences.

Confusion counts produce exact rates where denominators are nonzero and null otherwise. Grouped forecasts use rational probabilities, aggregate identical forecast values, and report Brier score, grouped absolute calibration error and natural-log loss. Impossible observations under the forecast produce an encoded infinite loss. No threshold selection or training is performed.

## Exact robust statistics

Samples are bounded to 100,000 integers or Fraction values, absolute magnitude at most 10^12, lying on the millionth-unit decimal grid. Outputs are exact fractions. Quantile probabilities must be Fraction values between zero and one with denominator at most 10^6.

| Statistic | Definition |
|---|---|
| Mean | sum divided by count |
| Median | central order statistic or mean of the two central values |
| MAD | median of absolute deviations from sample median, unscaled |
| Type-7 quantile | linear interpolation at index (n−1)p |
| IQR | Q(3/4) − Q(1/4) |
| Trimmed mean | remove equal numbers of observations from sorted tails |
| Winsorized mean | replace tails by nearest retained values |
| Median of means | median of consecutive balanced block means; order dependent |

Example: measurements (10, 11, 12, 13, 100) have exact mean 146/5 = 29.2, median 12, MAD 1 and IQR 2. This example demonstrates different location summaries; it does not identify the cause of the extreme observation.

### Retained-sample enclosures

Let sorted measurements be x_0 through x_(n−1). Delete exactly d values, leaving m=n−d. Attainable mean extrema are the averages of the smallest and largest m values. For the median, define j=floor((m−1)/2), k=floor(m/2); the attainable bounds are (x_j+x_k)/2 and (x_(j+d)+x_(k+d))/2. A strict majority in a closed interval implies the sample median lies in that interval.

These are deterministic finite-sample statements, not population confidence intervals. Tests enumerate retained positions independently, including duplicates. See [D1](CAMPAIGN_D1.md), [D2–D4](CAMPAIGN_D2_D4.md), [D5](CAMPAIGN_D5.md) and [G2](CAMPAIGN_G2.md).
