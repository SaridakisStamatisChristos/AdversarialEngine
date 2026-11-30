# G3 — resource and reliability assurance (candidate)

## Verified predecessor

G2 PR #23 exact head 13e4a41faaac7203deccf9e2692274a7b87d8c63: all 18 PR workflows passed. Adversarial run 46360233349, mutation job 141653499235, logs explicitly recorded M01–M10 killed, baseline and restored baseline passed, zero survivors and invalid mutations. All six property jobs passed. Merge 265e93c688c004530bfdf9e0dec301fb336173e5 has identical tested tree 9899f081625c9fdbd0e6959d614216d0a9d310a5. This is a targeted mutation result, not a whole-project score. Separate post-merge runs not claimed.

## Reliability

Maintain synchronous loopback-only server and bounded single job worker. A per-connection 30-second watchdog shuts down socket I/O even when intermittent input avoids the existing five-second inactivity timeout. Timer is cancelled and joined before socket disposal. The watchdog is an I/O deadline only, not a CPU deadline or rollback mechanism. If application validation is in progress, that work may complete and a durable write may commit despite client disconnection. No remote/public deployment or hostile local denial-of-service isolation is claimed. Response writes handle disconnects without second response attempts. Worker timeout checked before accepting a completed process on each poll; existing output file size monitoring remains sampled, not an OS quota. No native protocol or algorithm changes.

Tests: partial connection timeout and subsequent healthy request, oversized/timeout/cancelled worker and follow-up, injected publication failure with no durable ghost then retry, abrupt child exit inside uncommitted transactions in both SQLite stores and successful reopen/write. Process-crash simulation is not power-loss certification. No background jobs resume after process restart.

## Resource protocol

Three fresh Python processes per fixed workload: actual studio reference worker at 1,000,000 fictional observations; exact 100,000-value robust summary; C5 portable evidence generation and SQLite roundtrip. Log host, Python, CPU model where available, logical CPUs, CI commit/run, monotonic wall duration, self/child CPU time, process peak RSS and output bytes/digest. Linux getrusage reports KiB; self and waited-child peak RSS are separate high-water marks, not simultaneous aggregate process-tree memory. No Windows memory measurement claim. Each trial must preserve identical output digest and stay within 120 seconds measured workload time and 512 MiB per measured process. These are conservative acceptance ceilings for the named workloads, not latency SLAs, hard resource limits, or comparative speed claims. CI process timeout 150 seconds per isolated trial. Raw trials retained in artifact and logs. Existing E4/E5 native comparisons remain unchanged; no cross-host comparison.

All prior 18 workflows remain required; reliability.yml adds six recovery jobs and one Linux resource measurement job. Candidate CI pending. G4 packaging and G5 final acceptance remain open. No tag or distribution license change.
