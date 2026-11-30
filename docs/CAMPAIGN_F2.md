# F2 — local graphical research interface

Launch from repository root: python -m adversarial_engine.studio.http --port 8765
Open the printed http://127.0.0.1:8765 URL. Optional trusted --native-binary path. No network resources, telemetry, external integrations or automatic browser launch. Runtime standard library only.

Fixed overview, experiments, mathematics, robust statistics, native benchmarks, evidence and settings views. Responsive layout, keyboard focus, labelled controls, live status, result text, paired benchmark table and equivalent chart. Browser uses textContent, never renders report HTML. Decimal integer fields use BigInt validation and exact decimal JSON encoding to avoid uint64 precision loss.

Loopback IPv4 bind only. Exact Host validation, strict Origin on writes, per-process random CSRF token, no CORS, cross-site Fetch Metadata rejection, fixed asset routes, no request-supplied paths or commands, JSON body length cap, duplicate headers rejected, no chunked request support. CSP denies external resources and framing. HTTP/1.0 closes connections; single HTTP handler and independent single job worker; socket inactivity timeout is not a hard aggregate request deadline. Assumes trusted local OS/account and installed sources, not hostile local processes. Not an authenticated multi-user server. No auto-open, no public binding option. F3 adds durable records; F4 adds evidence import/export; F5 end-to-end hardening remains open.

F1 head 504a9787bdf5d7613a065d77740970c9fdcb1972 passed all 16 PR/push workflows; merged 3f0374bbfffcddc21c72e9aa2be76e8343b42f77 with identical tree 0a1b962a6b49ff65075589454f7184eabd3c92ee. Studio matrix run 46353296689.
