# AdversarialEngine

A CPU-only, offline laboratory for measuring ranking quality under corrupted feedback. All documents, queries, relevance labels and observations are generated locally from fictional data. This is not a Google replica and is not a tool for sending or disguising traffic to third-party services.

## Quick start (Python 3.11+)

```sh
python -m unittest discover -s tests -v
python -m adversarial_engine --sessions 10000 --seed 42
python -m adversarial_engine --sessions 1000000 --seed 42 --output report.json
python -m adversarial_engine.report report.json report.html
```

The report contains clean and contaminated results for BM25, pooled feedback, and a cohort-median estimator. Feedback is an abstract independent Bernoulli outcome, not a browser/session trace. Contamination is a fixed, non-targeted label-flip fault in synthetic cohorts. The engine does not model evasion, real users, networks or service-specific internals.

Experiments share the same random draws between clean and corrupted conditions; evaluation uses an independent, fixed relevance oracle. NDCG and top-1 accuracy are macro-averaged over queries. The cohort estimator assumes independent comparable cohorts, and is not a general guarantee of robust ranking.

No runtime dependencies, GPU, accounts or network access required. The initial reference implementation is sequential. The one-million-session command is a workload target, not a performance claim.

See [contracts](docs/CONTRACT.md), [methodology](docs/METHODOLOGY.md), and [evidence ledger](docs/EVIDENCE.md).
