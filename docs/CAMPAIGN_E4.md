# E4 — frozen profiling baseline, before optimization

Recovery: E2/E3 head 28fcc11e59e2dc320158dec5b26fa9316baefe1e passed all 14 PR and push workflows, including five native jobs in 46351060164. PR #15 merged at fceef834ac28a28b1f29e80164ab6d45144f3bfa; tree ed499b783d30817248f76c9ff01767c6ea05adca matches the verified head. Separate post-merge CI was running when profiling began.

## Predeclared workload and measurement protocol

Compare exact mean, midpoint median, raw MAD, and type-7 IQR as four scalar calls on the existing Python Fraction and C++ APIs. No ranking or external data. The serial native baseline is the unchanged E2 implementation. One warmup and five recorded trials for each case; include individual native kernel timings and all-four native kernel latency, Python four-API latency, and four CLI subprocesses end-to-end. Native end-to-end includes startup, input parsing, validation, exact encoding, and process wait; kernel latency excludes input creation and formatting. Python inputs are preconstructed Fraction values, as C++ ticks are preconstructed. Python scalar API is not the separately optimized Python summarize operation; no claim about that operation. No build time in any measurement. Timings use monotonic nanosecond clocks; no wall-clock threshold in hosted CI.

Frozen cases: 32, 4096, 100000 mixed signed ticks, ordered 100000 (same mixed values sorted), constant 100000, and alternating four extreme/adjacent ticks at 100000. Python Random seed 0xAE4001, reset per mixed sample. Record SHA-256 of exact input payload, exact reduced fractions, compiler and actual compile commands, source SHA/tree, OS, CPU and logical CPU count, serial thread count, warmups, raw trials, median/min/max. Exactness gate: every warmup and measured result must agree with the reference; missing, duplicate or wrong records fail. Timing and deterministic correctness artifacts are separate. Compare candidate later against this unchanged serial path in the same process/host; report losses and do not infer controlled speedups by comparing different hosted runner jobs. Optimization selection follows observed profiling, not an arbitrary speed target. Parallelism is not assumed worthwhile; if introduced, verify thread-count equivalence.

## Execution

    cmake -S native -B native-profile-build -DCMAKE_BUILD_TYPE=Release -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DAE_BUILD_BENCHMARK=ON -DCMAKE_CXX_COMPILER=g++
    cmake --build native-profile-build --parallel 2
    python native/bench/profile.py --bench native-profile-build/ae_kernel_bench --cli native-profile-build/ae_native --compile-commands native-profile-build/compile_commands.json --compiler g++ --output native-profile-evidence

Linux/GCC profiling lane is additive, opt-in. Existing 14 workflows unchanged. No native implementation optimized yet. E4 candidate selection and E5 evidence consolidation remain open until actual measurements are inspected. No production/readiness or speed claim.
