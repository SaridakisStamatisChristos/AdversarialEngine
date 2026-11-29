# Experimental methodology

The corpus has six topics, each with four fictional documents; one lexical distractor repeats the topic term. Ground truth is fixed before sampling. Uniform independent observations deliberately remove position bias from this first experiment. Relevance maps to Bernoulli positive-feedback probabilities 0.08 + 0.25r. Clean and contaminated conditions use exactly the same observations and exposure counts. A fixed cohort has its outcome labels inverted; there is no adaptive search for harmful perturbations or external target.

The pooled estimator uses a Beta(1,1) posterior mean. The cohort median uses the median of observed cohort posterior means. Equal weighting trades efficiency for resistance to a minority of corrupted cohorts, assuming comparable independent cohorts; no universal guarantee is claimed.

NDCG@5 uses exponential gain and logarithmic discount; zero ideal gain returns zero. Top-1 measures whether the first document has maximal oracle relevance. Ties use fixed document order. Metrics average equally across queries. Wilson intervals describe the pooled Bernoulli rate under this independent sampling model; they are not uncertainty intervals for NDCG or causal effects.

The TV example illustrates optimal Bayes accuracy under equal priors with known distributions. It is not a detector evaluation. The report's aggregate health statistics are descriptive, not bot classification.

Future defensive research: broader fictional corpora, controlled position bias, independent holdout seeds, confidence intervals for ranking differences, benign drift and false-positive evaluation, robust estimation ablations, profiling and native acceleration. Do not extrapolate these experiments to any proprietary search system.
