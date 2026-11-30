# G4 — offline packaging and operations (candidate)

## Prior evidence

G3 PR #24 exact head d6e72aa70716ad79cf9d14383c8b1ae60bb98e2d passed all 19 PR workflows. Resource and reliability run 46361130364 passed six recovery jobs and resource job 141656303749. Merged main 45c74d9700087cb5ff4899bdf729ad15d075ffac has identical tested tree d38a26086e9cf1ae0b85845d75457c5eabf2bb43. Raw observed trials retained in evidence/G3-resource-observed.json; full environment in original artifact 15350746235. Three workload medians: reference million 856210799 ns, exact summary 310037420 ns, evidence roundtrip 19721244 ns. All trial digests repeated and resource ceilings passed. Per-process RSS only, not whole-process-tree memory. No separate postmerge CI claim.

## Packaging decision

Standard setuptools pure Python wheel, pinned build-time tools and no runtime dependencies. Version sourced from existing engine __version__; deliberately not bumped here. Wheel includes installed GUI assets and exact copies of frozen E4/E5 ledgers, with source tests requiring byte equality to the historical originals. HTTP reads the packaged copies rather than checkout docs. Original ledgers and mathematical schemas unchanged. Optional trusted C++ binary built separately; no prebuilt native distribution, no installer/executable claim. License remains unspecified pending owner decision.

Wheel payload and RECORD checked against checkout, no unexpected application files, no declared runtime dependencies. Fresh venv, offline pip install/check, console help, actual exact worker, local HTTP routes and byte-preserving evidence roundtrip from an unrelated directory. CI uses six Python/OS cells. Build dependency provisioning in CI is not claimed offline; the prepared build and install are index-free. Package hashes are integrity evidence, not signatures. No bitwise cross-host reproducible build claim. See INSTALL.md for owner workflow and recovery instructions.

All 19 previous workflow gates retained and packaging.yml added. Actual candidate results pending. G5 final acceptance, version decision, release tag and redistribution authorization remain open.
