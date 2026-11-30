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

## Local Research Studio

```sh
python -m adversarial_engine.studio.http --port 8765
```

Open the printed loopback address. Optional `--workspace` selects a local experiment database directory; `--native-binary` explicitly configures a trusted compiled native executable. Completed experiments are persisted without overwrite, can be reopened, compared when compatible, and rerun as new records. See [F2 interface](docs/CAMPAIGN_F2.md) and [F3 records](docs/CAMPAIGN_F3.md). No runtime network resources or additional dependencies.

The Evidence view imports validated portable JSON evidence into a separate immutable local library, supports byte-preserving download, and exposes the frozen native timing ledgers. Saved B4/C5/D5 experiments can export their original report members and separate record metadata. See [F4 portability](docs/CAMPAIGN_F4.md) and [F5 integration](docs/CAMPAIGN_F5.md). Imports never execute experiments. Final release acceptance is tracked in [G5](docs/CAMPAIGN_G5.md).

## Offline installation

Build a wheel with Python 3.11+ and the pinned build tools already installed:

```sh
python -m pip wheel --no-build-isolation --no-deps --no-index . -w dist
```

Install the resulting wheel in a clean virtual environment using `python -m pip install --no-index --no-deps <wheel-file>`. Launch `ae-studio` or `python -m adversarial_engine.studio.http` from any working directory. No runtime third-party packages are required. The optional native executable is built separately and selected explicitly. See [installation and operations](docs/INSTALL.md). CI wheels are verification artifacts, not an authorized public release. Version 1.0.0 is a release candidate pending exact-head acceptance; no publication or licensing decision is implied.

## Release assurance

See [changelog](CHANGELOG.md), [release gate inventory](docs/release-gates.json) and [G5 acceptance protocol](docs/CAMPAIGN_G5.md). Historical benchmark/resource evidence remains under docs/evidence. CI artifacts are not an authorization to redistribute the software.
