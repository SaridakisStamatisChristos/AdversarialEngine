# F4 — portable evidence library (candidate)

## Prior evidence

PR #19 head 6d3205203edc59527a9a83d21446d9a7011116a4 passed 16/16 workflows. Studio run 46355094286 passed six Linux/Windows Python 3.11–3.13 jobs plus Chromium job 141637238178. Merged main efafe8bebf09785631ae939bae47bc7a2bd8d60c has identical tested tree d3eb744a54968fcc17a320d9da3c53cb35cf455d. Separate post-merge runs not claimed.

## Scope and contracts

Owner-selected CLI files/directories, offline only. B4 adapter delegates to the existing hash verifier after strict bounded parsing and copying only the five fixed member names into a private temporary directory. C5/D5 distinguish matching-runtime exact replay from incompatible-runtime hash consistency. Native E4/E5 ledger adapters validate fixed schema, provenance field shape, and five-trial min/median/max arithmetic; no original artifact authentication or cross-host superiority claim. No imported content executes. Original reports and provenance bytes remain unchanged in a versioned base64 JSON envelope. Import validates and publishes a new portable library file, separate from the F3 executable job database; no automatic deletion or indexing.

Fixed member names, 16 MiB per file, 32 MiB aggregate, 46 MiB portable input, 32 nesting levels and 500,000 traversed JSON nodes per object. Strict UTF-8, duplicate key and nonfinite rejection including overflowing float literals. No archive extraction, imported filenames, symlink or detectable junction traversal. JSON parser itself remains bounded by input size and runtime recursion limit; no hostile concurrent filesystem writer supported. On Python versions without junction detection, junction checks are not guaranteed. Staging and fsync followed by exclusive hard-link publication; unsupported filesystem fails closed, no silent overwrite. Abrupt termination may leave staging files. No directory fsync or power-loss certification. CSV is limited to fixed native timing table schemas; no inferred speedups or spreadsheet formulas. HTML is escaped summary only with restrictive CSP. Exact original values retained in portable JSON. Existing source metadata may include information supplied by an evidence author; do not publish imported content without reviewing it.

## Commands

    python -m adversarial_engine.studio.evidence inspect e5 docs/evidence/E5-paired-observed.json
    python -m adversarial_engine.studio.evidence export e5 docs/evidence/E5-paired-observed.json portable.json
    python -m adversarial_engine.studio.evidence import portable.json library-copy.json
    python -m adversarial_engine.studio.evidence csv e5 docs/evidence/E5-paired-observed.json timings.csv
    python -m adversarial_engine.studio.evidence html e5 docs/evidence/E5-paired-observed.json inspection.html

Kinds b4 (directory), c5, d5, e4, e5 (files). Existing F3 comparisons remain unchanged; F4 provides a comparable exact timing table without inventing compatibility between different hosts. This is a CLI-first implementation: GUI import/export wiring and broader end-to-end release acceptance are deferred to F5, not claimed complete here.

## Verification

New matrix across Ubuntu and Windows Python 3.11–3.13, roundtrip all five evidence types, original byte/hash preservation, malformed/truncated/oversized input, path member rejection, tampered hash and same-runtime replay failures, incompatible-runtime label, native ledger arithmetic, exclusive publication and CSV/HTML checks. Existing 16 workflows retained; exact candidate execution pending. No production certification.
