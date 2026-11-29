# Campaign A contracts

| ID | Hard requirement | Acceptance gate |
| --- | --- | --- |
| R1 | Entire experiment runs offline on fictional data | source audit; runtime tests without network requirement |
| R2 | Deterministic paired simulation for same seed and runtime | replay equality, exposure conservation |
| R3 | Correct baseline retrieval and ranking metrics | independent analytic fixtures, permutation validation |
| R4 | Compare pooled and cohort-median estimators on fixed label corruption | analytic estimator fixtures and paired experiments |
| R5 | Validate numerical and CLI boundaries | malformed, overflow, nonfinite and zero cases |
| R6 | Local JSON and HTML report, never overwrite existing reports | subprocess integration tests |
| R7 | CPU-only million-observation execution | CI scale job; no speed claim |
| R8 | Portable Python 3.11+ reference | OS/version CI matrix |

Assumptions: A1 Python stdlib selected for auditability before native optimization. A2 abstract independent Bernoulli observations, fixed uniform exposures, nine cohorts, fixed label inversion in one cohort. A3 fixed fictional relevance labels; no real user inference or external service model. A4 deterministic replay scoped to same runtime version; floating-point cross-platform bit identity is not promised.

Non-goals: network clients, external search engines, browser automation, proxy integration, traffic disguise, targeted manipulation, live deployment. No service authentication, database migrations, or multi-tenancy apply to this local CLI. Production readiness requires evidence beyond the initial reference implementation.
