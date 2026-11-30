# F5 — integrated offline research studio (candidate)

## Previous verified evidence

F4 PR #20, exact head df9e937cd81349cea078f5baab4ca5b0ea4bb5ac: 17/17 workflows passed, including all six Ubuntu/Windows Python 3.11–3.13 portability jobs in run 46355941130. Merged main deb20660e4e0a0aca1e1dc57d4c5abd48531a03b has identical tested tree b404b77f778b7d27f3e62a1e7c9588868cc27ba2. Separate post-merge runs not claimed.

## Integration

Evidence view exposes portable file selection, explicit import, refresh, inspection and exact byte download. Imported evidence lives in a separate append-only SQLite database (evidence.sqlite3) in the owner-selected workspace, never the executable experiment store. Content-addressed IDs are SHA-256 of exact envelope bytes; identical reimport is idempotent. Validate on import and reopen with F4 adapters, retain original bytes, display verification category and unsigned limitation. Library list exposes IDs and lengths, not a verification claim. No automatic execution or conversion to requests. 32 entries and 64 MiB logical payload budget; UI upload cap 12 MiB, CLI F4 remains 46 MiB. No automatic eviction or deletion. Separate experiment and evidence persistence; no cross-database atomicity claimed.

Saved B4/C5/D5 experiments expose validated portable evidence downloads preserving report member bytes. Saved record metadata can be exported separately; F4 envelope is unchanged and does not embed the F3 execution record. Built-in E4/E5 ledger downloads support portable JSON, CSV and escaped HTML summaries, with structural-only provenance verification. Other experiment results remain available in the existing result view.

Fixed loopback routes only; original job-body cap unchanged. Evidence upload has its own strict length bound, same Host/Origin/token and transfer-encoding checks. Browser-selected file bytes only, no caller-supplied server paths, no remote URLs, no archive extraction. Downloads are attachment responses with generated ASCII names and non-executable MIME. Imported content displayed only through textContent. No external resources or AI calls. A single HTTP handler and socket inactivity timeout are retained; hostile local peers, malicious local DB writers, hard disk quotas and power-loss certification remain outside verified scope. Large unauthorized uploads may close without a complete response; bounded rejection drain remains unchanged. SQLite FULL and explicit close, rollback on failure; no cross-platform power-loss claim.

## Acceptance

Real Chromium test extends the existing mobile-width job run, rerun, compare and reload checks with built-in evidence download, import, inspection and re-download. HTTP tests cover actual B/C/D worker results, invalid and unauthorized uploads, idempotency, exact download bytes, separate records, restart/reopen, fixed native ledger exports, incompatible record export and traversal rejection. Library tests cover quotas, immutable triggers, corruption and explicit connection closure. Existing workflows remain intact; new tests in existing matrix and full reference discovery. Exact-head execution pending. G1–G5 audit, fuzzing, reliability, packaging and final acceptance remain open. No production release claim.
