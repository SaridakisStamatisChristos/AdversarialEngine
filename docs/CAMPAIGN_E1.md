# E1 — native exact architecture

Base: 3bcb65dbe5a5711a8aa558fa8fa4d48a55d980d4, tree b911a09b938e5ba5affc753303852ff62cad6547.
All thirteen separate main push workflows completed successfully. Python remains unchanged.

## Decision and contract

C++20 standalone library and opt-in CLI, CMake 3.20+, Boost.Multiprecision cpp_int (Boost Software License 1.0, external build dependency, no vendoring or license changes). Python-only operation needs neither CMake nor Boost. Multiprecision avoids compiler-specific 128-bit types and unchecked narrowing. Checked signed 64-bit parsing; validate ticks before computation. Every mean sum is bounded by 10^23 in magnitude; denominators by 10^11. Median midpoint numerator is bounded by 2*10^18. Future rational comparisons and interpolations use arbitrary precision as well. No binary floating arithmetic. Canonical gcd reduction, positive denominator, zero 0/1. Values are in original units, not ticks.

Protocol AE1 is a single whitespace-separated ASCII request on stdin, terminated by EOF:
AE1 mean N T1 ... TN
AE1 median N T1 ... TN
N is 1..100000. Each tick is a canonical decimal signed integer in [-10^18,10^18]. No plus, leading zeros, negative zero, floating values or extra tokens. ASCII space, tab, LF, CR only; tokens <=32 bytes; entire request <=2200000 bytes including whitespace. This covers all valid grid samples with single-space separators. Output exactly OK numerator/denominator and LF on success (exit 0); ERR invalid_request on stderr (exit 2) or ERR internal_failure (exit 3); no partial success on invalid input. OS I/O failure may produce partial bytes; callers must check exit status. CLI is local, one request per process; no network, service or shell execution. Library rejects invalid samples before sorting or accumulation. Mean uses O(n) additions, median O(n log n) comparisons and O(n) storage.

## Build
    cmake -S native -B native-build -DCMAKE_BUILD_TYPE=Release
    cmake --build native-build --config Release
    ctest --test-dir native-build -C Release --output-on-failure
    python native/tests/protocol_test.py native-build/ae_native

On Windows with vcpkg install boost-multiprecision:x64-windows and configure with the vcpkg CMake toolchain; executable is native-build/Release/ae_native.exe for multi-config generators. No runtime network requirement. Disable native by not building or invoking it.

## Evidence gates
E1 integer contracts: native analytic tests for bounds, signed parsing, half ticks, extreme sums, immutable input, invalid sample sizes, canonical rational sign/gcd. Protocol tests exercise invalid tokens, trailing data and total byte bounds. New Linux/Windows Debug/Release and Linux ASan/UBSan gate; all prior gates preserved. Actual exact-head CI pending. E2 kernels and E3 differential tests remain outstanding, as do E4/E5 benchmark evidence and F/G. No speed, equivalence or readiness certification.
