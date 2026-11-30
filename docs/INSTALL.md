# Offline installation and operations

Python 3.11–3.13 on Linux and Windows is the tested target matrix. A pure Python wheel contains the engine, GUI assets and frozen E4/E5 ledger copies. No third-party runtime dependency, GPU, external account or model required. A browser is needed for the GUI. CI installs pinned build tools from its package index during setup; local builds can instead install those tools from an owner-provided wheelhouse. Neither wheel build with prepared tools nor wheel installation requires network access.

## Build and install

    python -m pip install --no-index --find-links /path/to/wheelhouse setuptools==80.9.0 wheel==0.45.1
    python -m pip wheel --no-build-isolation --no-deps --no-index . -w dist
    python -m venv .venv

Activate the environment using your OS's standard activation command, or call its Python executable directly. Install the exact wheel file from dist:

    python -m pip install --no-index --no-deps <wheel-file>
    python -m pip check
    ae-studio --port 8765

Open the printed http://127.0.0.1:8765 address. The GUI is loopback-only, single local owner, no external resources. Choose --port 0 for an available ephemeral port. Use --workspace with a new owner-selected directory if desired. The default workspace is ~/.adversarial-engine/studio. Do not expose the port through a proxy or port-forwarder.

## CLI

    ae-research --sessions 10000 --seed 42 --output report.json
    python -m adversarial_engine.report report.json report.html
    ae-experiment measurement_summary
    ae-evidence --help

All commands also have their original python -m entrypoints. Output files use exclusive creation where documented; no automatic deletion.

## Optional native acceleration

A C++20 compiler, CMake 3.20+, and Boost 1.74+ headers are required to build the separate native executable from the source checkout. Obtain these prerequisites before offline use.

    cmake -S native -B native-build -DCMAKE_BUILD_TYPE=Release
    cmake --build native-build --config Release
    ctest --test-dir native-build -C Release --output-on-failure

On Windows use the appropriate Boost toolchain configuration documented in native CI. The binary path varies by generator. Supply its absolute path through ae-studio --native-binary or ae-experiment --native-binary; do not install an untrusted executable. Native execution is optional; the wheel contains no binary and no fallback when explicitly selecting native fails.

## Data recovery and operating limits

Stop the studio before copying the workspace. Back up the entire workspace directory, including SQLite sidecar files if present. Restore into a separate directory and reopen using --workspace. Existing schemas remain unchanged. No automatic migration or repair of corrupted data. Imported portable evidence never executes; hashes are unsigned integrity checks, not authenticity. Limits and threat model are in G1–G3. Do not use the service as a multi-user server. On a lost response after a write, reopen/list before retrying; evidence imports are content-idempotent, experiment submissions are not persistent idempotency keys. Package uninstall does not remove workspace files.

## Verification

The CI installation gate builds a wheel, checks its RECORD and every application payload byte against source, installs it in an isolated virtual environment without index or dependencies, exercises all console entrypoints, exact worker, loopback GUI resources and evidence import/export outside the checkout. The wheel is a candidate artifact; no license or redistribution approval is implied.
