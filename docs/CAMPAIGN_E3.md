# E3 — cross-language exact verification

The Python Fraction implementation remains the semantic authority. This stage adds a black-box subprocess differential test, not a new experiment or a change to the Python reference. Each response is compared byte-for-byte to the canonical rational(s) of the real Python implementation, including explicit errors and majority booleans. Independent standard-library statistics and exhaustive retained-subset enumeration additionally check the reference on the small grid.

Verification domain: all ordered samples of lengths 1..3 from {-3,0,5} ticks (39 samples), all legal trims/block counts/deletions on that grid, fixed rational quantile and majority queries; seeded boundary cases (seed 0xAE2026); adjacent extreme ticks, even/odd, ties, order witnesses, quantile endpoints and non-grid quantile probabilities; maximum 100000-element samples and output vector; signed-64-bit parameter boundary failures and invalid input agreement. Protocol syntax errors are separately covered by E1/E2. The native wire accepts canonical signed decimal parameters and positive quantile denominator; Python object API has a wider representation domain, e.g. Fraction normalizes a negative denominator before native conversion. No claim of exhaustive verification over all allowed samples.

Run after native build:
    python native/tests/differential_test.py native-build/ae_native

Windows multi-config path: native-build/Release/ae_native.exe (or Debug). Linux/Windows Debug/Release CI execute the full suite. Sanitizers retain the analytic and protocol tests, not the full differential matrix. This is a separate arithmetic oracle and implementation, not independent human certification. Evidence pending exact-head execution. E4/E5 optimization/benchmark evidence, F and G remain open.
