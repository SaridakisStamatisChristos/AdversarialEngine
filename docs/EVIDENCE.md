# Evidence ledger

Initial reference candidate. This ledger distinguishes implementation from observed verification.

R1 source design: local standard-library only; formal offline runtime audit pending.
R2–R6: implementation and test fixtures committed; execution evidence is the CI run for the exact revision.
R7: one-million-observation CI job configured; runtime and resource evidence pending.
R8: Linux/Windows matrix configured; compatibility pending observed results.

No independent production-readiness certification, real-world detection accuracy, external ranking effectiveness, or SOTA claim is made. Native backend, richer simulation, defensive detector validation, statistically rigorous multi-seed benchmarks and packaging remain future campaigns.

Rollback: discard the campaign branch or revert its merge commit. No persistent database or service state is touched.
