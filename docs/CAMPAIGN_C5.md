# C5 — mathematical evidence consolidation

## Prior evidence

C4 head d6b6fbe4b6ee071a5616b454ee404a01cd463957 passed nine workflows: 46317913199, 46317913174, 46317913205, 46317913191, 46317913172, 46317913202, 46317913268, 46317913233 and 46317913209. PR #9 merged at b71586b8dba3370433049f40e8d8c50b2a9183b0.

## Contracts

- Consolidate the four existing mathematical diagnostic reports without changing their APIs or semantics. Campaign B's four-report bundle remains unchanged.
- Standalone schema version 1 includes engine/runtime metadata, fixed scope, reports, and member SHA-256 digests computed over canonical UTF-8 JSON.
- Verification requires the exact expected member set, canonical bytes, correct hashes and byte-identical replay against the installed engine. Reject duplicate keys, nonfinite constants, malformed input, unsupported schema, and bundles above 2 MiB.
- Replay is scoped to the installed implementation and recorded runtime metadata; portability of identical bytes across runtimes is not promised.
- Exclusive output file creation prevents silent overwrite. Interrupted writes may leave an incomplete file; verification rejects it. No concurrent hostile filesystem writer is supported.
- Unsigned evidence does not establish historical origin, independent scientific validity, or real-world performance. These are fixed mathematical examples only.
- No changes to the earlier engines or CI gates, no external traffic or adaptive targeting.

## Run

```sh
python -m adversarial_engine.math_suite build mathematics.json
python -m adversarial_engine.math_suite verify mathematics.json
python -m unittest discover -s tests -v
```

## Verification

Independent member/digest comparison, deterministic replay, recomputed-hash tampering, schema and runtime mismatch, malformed input, bounded reading, and CLI overwrite protection. New CI generates and archives the mathematical evidence file and verifies byte-identical replay. Exact-head execution remains pending.

Campaign C closes only once its new and preserved gates pass. Campaign D will focus on general-purpose robust estimation for offline aggregate measurement quality, with independent analytic correctness tests. No production certification is claimed.
