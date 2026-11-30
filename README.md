# AdversarialEngine

**A lightweight, reproducible, offline scientific research studio.**

![Architecture](docs/graphics/architecture.svg)

AdversarialEngine combines a deterministic fictional-data research engine, mathematical diagnostics, exact rational statistical algorithms, an optional native C++20 backend, a browser-based local studio and a portable evidence library. Python runtime dependencies: zero. No GPU, AI model, hosted account or external service required.

> Scope: fictional offline research and generic mathematical diagnostics. This is not a public search engine replica, a live traffic tool, or a demonstration of external ranking effectiveness.

## Verified v1.0.0 engineering baseline

![Acceptance](docs/graphics/assurance.svg)

[PR #26](https://github.com/SaridakisStamatisChristos/AdversarialEngine/pull/26) passed all 21 required workflows and 59 jobs. The exact tested tree was merged as [0978b249](https://github.com/SaridakisStamatisChristos/AdversarialEngine/commit/0978b249a7163ce93d24c6f3119fec0684da597a). These are observed historical results, not a live CI indicator. No public release tag or distribution license is implied.

## Quick start

Python 3.11–3.13 is the verified target matrix.

```sh
python -m adversarial_engine.studio.http --port 8765
```

Open the printed loopback address in a browser. Use `--workspace ./research-workspace` to select a separate collection. Use `--port 0` for an available port.

```sh
python -m adversarial_engine --sessions 10000 --seed 42 --output report.json
python -m adversarial_engine.report report.json report.html
python -m adversarial_engine.studio measurement_summary
python -m adversarial_engine.math_suite build mathematics.json
python -m adversarial_engine.math_suite verify mathematics.json
```

For offline wheel installation, see [INSTALL.md](docs/INSTALL.md). After installation use `ae-studio`. The optional native executable is built separately.

## Capabilities

| Layer | Implemented capabilities |
|---|---|
| Reference research | Fixed fictional retrieval, paired aggregate faults, replicated evaluation, BM25 and TF-IDF |
| Mathematics | Information measures, exact combinatorial inference, aggregate quality, calibration |
| Exact statistics | Mean, median, MAD, type-7 quantile, trimmed/winsorized means, median of means, retained-sample enclosures |
| Native engine | Optional C++20 exact measurement backend with independent Python comparison |
| Studio | Fixed experiment registry, bounded worker, durable records, comparison, rerun and evidence inspection |
| Evidence | Versioned reports, original-byte preservation, separate evidence store, supported JSON/CSV/HTML export |
| Assurance | Cross-platform tests, native sanitizer, browser tests, selected mutations, recovery, resource profiling and clean install |

## Observed performance

![Resource profile](docs/graphics/performance.svg)

The v1.0 candidate passed all nine Linux resource trials. The chart reports median wall time and peak self RSS, not a guarantee for other hardware or total concurrent application memory. Historical native speedups are separately scoped to paired measurements. See [BENCHMARKS.md](docs/BENCHMARKS.md).

## Documentation

| Guide | Purpose |
|---|---|
| [User guide](docs/USER_GUIDE.md) | First experiment, GUI, records, exports, troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Components, execution lifecycle, data ownership, limits |
| [Mathematical reference](docs/MATHEMATICS.md) | Definitions, exactness, assumptions, interpretation |
| [Native engine](docs/NATIVE.md) | Build, backend selection, exact reference |
| [Evidence formats](docs/EVIDENCE_GUIDE.md) | Verification categories, portability, provenance |
| [Benchmarks](docs/BENCHMARKS.md) | Observed data and reproducibility |
| [Release acceptance](docs/RELEASE_ACCEPTANCE.md) | Exact baseline, workflow inventory, residual limitations |
| [Installation](docs/INSTALL.md) | Offline wheel, environment, backup and recovery |
| [Developer guide](docs/DEVELOPER_GUIDE.md) | Source map, tests, engineering change discipline |
| [Documentation index](docs/INDEX.md) | Original campaign contracts and historical documents |

![Campaign history](docs/graphics/campaigns.svg)

A–G were implemented and verified incrementally. See [CHANGELOG.md](CHANGELOG.md) and [release-gates.json](docs/release-gates.json).

## License and limitations

No license grant is specified by this documentation. The verified scope is a single-owner, offline research application on the tested operating-system/runtime matrix. The local service is not intended for public or multi-user deployment. Evidence hashes detect changes but do not authenticate authorship. Scientific conclusions remain conditional on supplied data and model assumptions.
