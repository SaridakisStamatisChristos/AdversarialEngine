# Optional native C++ engine

The Python wheel has no bundled native binary. Use Python for the complete default studio. The optional C++20 executable accelerates the fixed exact measurement protocol and is selected explicitly. It is not a replacement for every Python algorithm.

## Build

Install a suitable C++20 compiler, CMake 3.20+ and Boost 1.74+ headers before building.

```sh
cmake -S native -B native-build -DCMAKE_BUILD_TYPE=Release
cmake --build native-build --config Release
ctest --test-dir native-build -C Release --output-on-failure
```

On Windows use the appropriate Boost/vcpkg toolchain configuration in [native CI](../.github/workflows/native.yml); the executable location depends on the generator.

```sh
python -m adversarial_engine.studio measurement_summary --backend native --native-binary native-build/ae_native
python -m adversarial_engine.studio.http --native-binary native-build/ae_native
```

Use a trusted owner-selected binary. Native unavailability or reference mismatch is an explicit failure, not a silent fallback.

```mermaid
flowchart LR
    A[Fixed measurement fixture] --> B[Python Fraction oracle]
    A --> C[C++20 AE1 executable]
    B --> D{Exact rational strings match}
    C --> D
    D -->|Yes| E[Publish exact-reference result]
    D -->|No| F[Fail closed]
```

The additive AE1 summary returns the four exact statistics from one invocation. Historical scalar kernels remain. The service checks output against Python exact reference before publication. Differential tests, native unit tests, protocol tests, studio integration and Linux sanitizer are required gates. Builds on both Linux and Windows cover Debug and Release.

For benchmark evidence see [BENCHMARKS.md](BENCHMARKS.md). Historical paired improvements are workload-specific and do not imply that calling the native process is always faster than Python. See [E1](CAMPAIGN_E1.md)–[E5](CAMPAIGN_E5.md) for protocol and measurement history.
