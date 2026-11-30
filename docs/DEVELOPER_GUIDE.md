# Developer guide

## Repository map

| Path | Responsibility |
|---|---|
| adversarial_engine/core.py | Fictional reference corpus and paired evaluation |
| evaluation.py, benchmark.py, defensive.py | Replication, frozen lexical and fixed aggregate diagnostics |
| information.py, inference.py, quality.py, calibration.py | Mathematical diagnostics |
| robust.py, estimators.py, bounds.py | Exact statistics and finite-sample enclosures |
| suite.py, math_suite.py, robust_suite.py | Versioned evidence |
| adversarial_engine/studio/ | Registry, service, worker, jobs, records, HTTP and evidence |
| adversarial_engine/studio/assets/ | Installed offline GUI |
| adversarial_engine/studio/ledgers/ | Installed copies of historical native ledgers |
| native/ | C++ exact arithmetic, CLI, benchmarks and differential tests |
| tests/ | Python and browser regression tests |
| tools/ | Mutation, resource, package and release checks |
| .github/workflows/ | Required CI gates |

Bare module filenames are relative to adversarial_engine.

## Development loop

```sh
python -m compileall -q adversarial_engine tests
python -m unittest discover -s tests -v
python tools/mutation_gate.py mutation-results.json
```

The mutation tool changes only isolated temporary copies, restores baseline, and requires assertion failures for all ten selected defects. Full project mutation coverage is not established. The browser test requires Playwright and Chromium as development dependencies; see the [studio workflow](../.github/workflows/studio.yml).

### Change discipline

- Keep fictional offline scope and fixed request registry intact.
- Update contracts before changing mathematical semantics.
- Add an independent oracle or explicit boundary witness for changed behavior.
- Keep historical ledger bytes unchanged and verify packaged copies.
- Do not silently relax thresholds or remove required CI jobs.
- Keep feature implementation separate from acceptance claims.
- Distinguish exact mathematics from floating-point diagnostics and timing measurements.

## Package and release workflow

Build the pure Python wheel using pinned tools from [INSTALL.md](INSTALL.md). Use `python tools/package_smoke.py dist package-evidence.json` to validate the payload and clean install. Build native separately where required. The release manifest tool hashes committed tracked bytes and validates the expected CI inventory. An independently retrieved snapshot is required for structural CI verification; synthetic test snapshots are never evidence of actual CI success.

A documentation-only change does not inherit the exact prior Git tree's CI identity. Run the existing gates for a new candidate if accepting the new tree. No publication or tag without owner approval. Do not add a license without authorization.

See [AGENTS.md](../AGENTS.md), [release gates](release-gates.json) and [G5](CAMPAIGN_G5.md).
