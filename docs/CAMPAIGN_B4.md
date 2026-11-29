# B4 — scientific consolidation

## Prior evidence
B3 head a576c20df485f22868640b3a882d62bfb8bb785d passed Actions runs 46303931033, 46303931057, 46303931029 and 46303931092. PR #4 merged at b18a401618a02c51a6da159694053a6695a9ca1e. Earlier engines and gates are unchanged.

## Contracts
- A single local command emits the four existing reports without modifying their semantics.
- Canonical JSON uses sorted keys, UTF-8 and finite numeric output. A versioned manifest records engine/runtime, parameters, dataset digest, SHA-256 and exact bytes for each report.
- Output directory must not exist; reports are exclusively created, manifest last. Interrupted publishing may leave an incomplete directory; verification rejects it. No deletion or overwrite of existing evidence.
- Verification rejects extra/missing members, symlinks, oversized reports, unexpected member names, byte or digest mismatches, inconsistent corpus identity and selected parameter inconsistencies.
- Manifest is unsigned; integrity checks do not prove origin, full schema conformance, scientific validity or resistance to an attacker rewriting the whole bundle. No concurrent hostile filesystem writer is supported.
- Same runtime and inputs should replay byte-for-byte; cross-runtime identity is not promised.
- Offline fictional diagnostics only. No external traffic or service integration.

## Run

```sh
python -m adversarial_engine.suite build bundle --sessions 10000 --replicates 20 --seed 42 --k 5
python -m adversarial_engine.suite verify bundle
python -m unittest discover -s tests -v
```

Four reports: reference.json, replicated.json, lexical.json, defensive.json. Manifest: manifest.json. The reference experiment and replicated experiment are distinct report families, not a pooled inference. Do not combine corpus metrics into a global real-world effectiveness score.

## Evidence
CI adds bundle build, integrity verification, byte-identical replay and artifact retention. Unit fixtures cover digest recomputation, corruption, missing/extra members, traversal-like manifest keys, parameter mismatch and exclusive publication. New execution evidence remains pending exact-head CI. Reverting the PR leaves prior CLI interfaces intact.

Campaign C next: defensive mathematical diagnostics, divergence and uncertainty under explicitly stated assumptions. Production readiness still requires further assurance.
