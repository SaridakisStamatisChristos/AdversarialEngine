# G2 — adversarial verification (candidate)

## Previous verified evidence

PR #22 exact head 0fb29f4cc3de150bc62696ab05fb5d770428f0a3: 17/17 PR workflows successful. Reference workflow 46358617195 passed six Linux/Windows matrix jobs and million-observation scale. Merge 2273d8f05dea23e2e38846eb33315aee654fd8e0 has identical tested tree 1cb9131f0f4e31768a7ce53e8f42ad50798a9498. Separate post-merge runs not claimed.

## Verification method

Independent small-domain enumeration of Bernoulli bit strings and fixed-margin row memberships, exact rational reference median and retained-position enumeration, independent Holm prefix maximum oracle, deterministic seeded metamorphic checks for reflection and permutation, typed request rejection and uint64 roundtrips, strict JSON and portable evidence negative cases. Fixed seeds, bounded inputs, no service traffic, no change to mathematical semantics. These tests run both under normal reference discovery and in a dedicated cross-platform matrix.

Ten frozen single-site source mutations cover median, trimmed mean, retained enclosure, fair binomial, Fisher ties, Holm monotonicity, strict integer typing, duplicate JSON keys, portable digest and depth budget. Each is applied to an isolated temporary copy, compiled, run against its designated witness, restored, and counted as killed only if a unittest assertion fails. Unexpected errors, import errors, timeout and survivors fail the gate. Baseline and restored baseline must pass. Source anchors must match exactly once. No test threshold weakening, no arbitrary code supplied by imports. The artifact records actual per-mutant disposition; this is a targeted mutation gate, not a whole-codebase mutation score. No equivalence claims. Candidate results pending.

## Residual work

Full native and Python codebase mutation coverage is not established; existing native exact and protocol verification remains required. Fuzzing is deterministic bounded property testing, not coverage-guided fuzzing. G3 handles reliability and resource measurement, including synchronous HTTP inactivity deadlines, G4 packaging, G5 exact release acceptance. G1 release gate inventory retains all 17 prior workflows; G2 adds adversarial.yml as a required release gate. No production certification.
