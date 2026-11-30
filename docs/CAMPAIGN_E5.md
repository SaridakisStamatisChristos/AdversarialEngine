# E5 — paired benchmark evidence candidate

E4 baseline measurements and run identifiers are preserved in docs/evidence/E4-baseline-observed.json. Original artifact contains separate correctness/timing records and compile commands. The original scalar kernels and frozen six workloads remain unchanged.

## Comparison contract
Same host, same binary, same samples. Compare serial four scalar APIs vs summarize_four; both return the exact same four reduced rationals. Alternate pair order by trial parity for kernel and CLI comparisons. Retain one warmup, five measured trials, raw times, median and range, and all prior baseline paths. The CLI comparison is four scalar subprocesses vs one summary subprocess; includes startup and parsing. All results including warmups must match the independent Python Fraction reference. No speed threshold, no removal of unfavorable cases. Python comparison still refers to four scalar calls, not Python summarize. Both native variants are serial; no unmeasured multicore claim. Hosted runner measurements are observational and cannot establish general speed superiority.

Evidence schema 2 adds summary timings and counts to the independent E4 profiling reports (schema 1 remains historical). Correctness and timing artifacts remain separate, not a byte-identical timing replay. No existing B/C/D report schema or Python API changed. Compile commands, compiler, host metadata and exact source provenance included by the existing driver. Verification and timing remain pending on candidate head. E5 cannot close until measurements inspected, losses disclosed and all 15 workflows pass. Optional native acceleration remains opt-in.

Build and run as in CAMPAIGN_E4.md. AE1 summary is backward-compatible additive protocol; omit native build or use existing scalar commands to roll back feature usage. Revert PR for source rollback. No release or production certification.
