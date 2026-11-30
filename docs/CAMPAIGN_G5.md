# G5 — v1.0.0 release candidate and acceptance

## Verified predecessor

G4 PR #25 exact head 7d24e77fdf9c0a0fffaa36f37caae98f22876deb passed all 20 PR workflows and all required jobs inspected individually. Packaging run 46366419328: all six Linux/Windows Python 3.11–3.13 clean-install cells passed; six artifact archives observed, unexpired at inspection. Merge 5571dc1b464eade06f1f79daef5d550a8420bfd4 has identical source tree 36213aca55c27f29cb7e3802644eb2402a6e129e. Separate postmerge runs not claimed.

## Candidate

Set engine and wheel metadata to 1.0.0 on the candidate branch so the eventual accepted build uses the same tested bytes. This is not a tag, release publication, or claim of current CI success. No numerical contract, schema, runtime dependency, native protocol, historical evidence, or license change. Same-version C5/D5 replay remains exact; previous-version evidence imports retain original bytes and receive the existing incompatible-runtime hash-consistency label. Historical F3 records remain readable and rerunnable; version-different comparisons remain incompatible.

## Acceptance protocol

1. Preserve all 20 prior workflows and add release-candidate.yml.
2. Run full exact-candidate CI and inspect each required job. Policy in release-gates.json freezes named workflow and job inventories; skipped/cancelled/failed/missing/duplicate jobs fail the acceptance check.
3. Source manifest records committed bytes of every tracked file, Git checkout commit and tree, SHA-256 and length. On pull-request CI checkout may be a merge commit; verify its tree equals the candidate head tree before acceptance. No claim of signed source or reproducible wheel ZIP bytes.
4. Independently retrieve PR workflow/run/job metadata from GitHub, bind it to the exact candidate head and source tree, and verify via tools/release_acceptance.py. Synthetic tests only exercise validator behavior. A caller-supplied snapshot is not independent proof; do not manufacture it or treat successful structural validation as authentication.
5. Inspect mutation/resource/package evidence and confirm prior acceptance criteria, preserve old evidence. Record actual candidate results separately from source under test; do not self-referentially write claimed success into a candidate before tests.
6. Merge only verified exact head; verify main and source tree. No version tag, public release, or redistribution authorization without owner approval. License remains unspecified. Keep historical artifacts and previous wheel available for rollback; back up workspace before changing versions.

## Assurance scope

A–F and G1–G4 passed their bounded contract gates at the recorded predecessors. G5 candidate remains unverified until its complete CI evidence is observed. No guarantee of live search effectiveness, universal superiority, independent scientific validity, hostile local process isolation, physical power-loss safety, or commercial/enterprise certification. Pure Python wheel is installable offline; optional C++ source build separate. No native binary bundled. No changes to prior mutation thresholds. Explicit residuals: limited selected mutation coverage, fixed fictional inputs, Linux-only measured resource profile, single local HTTP handler with I/O but not CPU deadline, unsigned evidence and owner-controlled native executable.
