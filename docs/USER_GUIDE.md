# User guide

## Launch

Run from the checkout or install the wheel using [INSTALL.md](INSTALL.md).

```sh
python -m adversarial_engine.studio.http --port 8765 --workspace ./workspace
```

Open the printed loopback URL. Stop with Ctrl+C. Use port 0 when a fixed port is occupied. No internet connection is necessary at runtime.

## Choose a research operation

The studio exposes the fixed capability registry. It does not accept arbitrary Python, shell commands, remote URLs, user-defined ranking targets or uploaded executable workloads.

| Operation | Purpose | Parameters |
|---|---|---|
| reference | One paired fictional experiment | sessions, seed |
| replicated | Repeated paired experiments | sessions, replicates, seed |
| corpus | Frozen lexical retrieval benchmark | k |
| aggregate_diagnostics | Fixed aggregate measurement diagnostics | k |
| scientific_bundle | B4 consolidated research evidence | sessions, replicates, seed, k |
| mathematics | C5 mathematical evidence | None |
| robust_statistics | D5 robust statistical evidence | None |
| measurement_summary | Fixed exact measurement summary | case (0–3), optional native backend |

Sessions: 1–10,000,000; seed: unsigned 64-bit; replicates: 2–200; cutoff k: 1–10,000. Replicated and bundle requests have an additional 10-million total-observation budget. Defaults are 10,000 sessions, seed 42, 20 replicates, k=5 and measurement case 0. Python is the default backend.

## Interpret results

A reference report includes lexical baseline, clean and fixed-fault conditions, aggregate health, and a theoretical probability example. The two conditions share the same random observations. Results describe the fictional model only. Calibration sensitivity does not necessarily imply ranking change. See [MATHEMATICS.md](MATHEMATICS.md).

For repeatability, retain operation, normalized parameters, engine version and runtime. Repeating inputs in a compatible runtime can reproduce report bytes. Timings and record identifiers are not deterministic.

## Save, compare and rerun

The graphical studio persists successful jobs in the selected workspace. Use saved records to inspect report text, compare compatible reports, or rerun the original request as a new experiment. Different source/runtime provenance or incompatible operations prevent meaningful comparison. A rerun creates a new record; it does not overwrite the old one.

## Portable evidence

Use the Evidence view to inspect and import a portable JSON package. Imported files are not executed. Exact bytes are retained and can be downloaded again. The built-in E4/E5 timing ledgers are available as portable packages; the GUI provides E5 CSV and HTML links. Saved scientific, mathematics and robust evidence records can export portable packages. See [EVIDENCE_GUIDE.md](EVIDENCE_GUIDE.md).

## Example CLI workflows

```sh
python -m adversarial_engine.studio reference --parameters '{"sessions":10000,"seed":42}'
python -m adversarial_engine.studio measurement_summary --parameters '{"case":0}'
python -m adversarial_engine.suite build bundle --sessions 1000 --replicates 10
python -m adversarial_engine.suite verify bundle
python -m adversarial_engine.studio.evidence export b4 bundle bundle-portable.json
python -m adversarial_engine.studio.evidence import bundle-portable.json library-copy.json
```

Commands use POSIX shell quoting; in PowerShell, pass JSON through appropriate native argument quoting for your version. Prefer the browser for interactive parameter entry. Use new output paths: evidence publication refuses overwrite.

## Troubleshooting

| Symptom | Action |
|---|---|
| Port unavailable | Use --port 0 and open the printed URL |
| Native unavailable | Select Python or provide the correct trusted compiled binary |
| Invalid request | Check parameter names, integer types and total-observation budget |
| Workspace full | Stop and back up workspace; select a new directory |
| Incompatible comparison | Check original parameters, engine/runtime/source and backend identity |
| Incompatible replay label | Retain original evidence; replay requires matching engine/runtime |
| Lost response | Reopen records/library before retrying; completed writes may persist |
| Damaged database | Preserve original files and restore a known-good backup in a separate directory |

Never expose the loopback service through port forwarding. This is not an authenticated multi-user server.
