# Evidence, provenance and reproducibility

![Evidence architecture](graphics/evidence.svg)

**Integrity** checks whether bytes match recorded digests. **Local replay** checks whether the installed version/runtime reproduces a fixed report. **Authenticity** concerns who produced evidence; this application provides no signature or external attestation. None independently establishes scientific validity.

| Format | Contents | Verification category |
|---|---|---|
| B4 | Four fictional reports and manifest | hash_consistency |
| C5 | Information, inference, quality, calibration | local_replay if compatible |
| D5 | Exact descriptive and robust comparison examples | local_replay if compatible |
| E4 | Frozen native baseline ledger | structural_only |
| E5 | Frozen paired native timing ledger | structural_only |

C5/D5 imports from incompatible engine/runtime retain original bytes and receive hash_consistency_incompatible_runtime rather than a replay claim. Native timing ledgers validate shape and trial arithmetic; original execution is not authenticated by imported data.

## Portable envelope

The F4 schema-1 envelope has a kind and a fixed member map. Each entry contains base64 original bytes and a SHA-256 digest. The import adapter checks schema, expected member names, canonical base64, byte bounds, strict JSON and appropriate format-specific verification. It never uses imported content as executable requests or caller-chosen filesystem paths.

CLI limits: 16 MiB per member, 32 MiB aggregate decoded content, 46 MiB portable input, 32 nesting levels and 500,000 traversed JSON nodes per object. The studio uses its separate 12 MiB upload cap. Bounds do not claim hard process memory limits.

```sh
python -m adversarial_engine.math_suite build mathematics.json
python -m adversarial_engine.studio.evidence inspect c5 mathematics.json
python -m adversarial_engine.studio.evidence export c5 mathematics.json portable.json
python -m adversarial_engine.studio.evidence import portable.json portable-copy.json
python -m adversarial_engine.studio.evidence csv e5 docs/evidence/E5-paired-observed.json timings.csv
python -m adversarial_engine.studio.evidence html e5 docs/evidence/E5-paired-observed.json inspection.html
```

CSV is limited to native timing tables. HTML contains an escaped inspection summary, not the entire original package. Portable JSON retains exact report bytes. Publication uses exclusive staging and hard-link creation; unsupported filesystems fail closed. No archive extraction or automatic overwrite.

## Durable records versus imported evidence

Experiment metadata includes normalized request, source/runtime identity, verification label, result digest, timestamps and duration. Comparisons require compatible identity. Imported evidence lives in a separate append-only database keyed by envelope-byte hash. Identical reimport is idempotent. Imports do not create executable experiment records.

To preserve a workspace, stop the studio before copying the entire directory. Keep original package files and associated provenance if results will be shared. No authenticity or distribution license is implied.

See [F3](CAMPAIGN_F3.md), [F4](CAMPAIGN_F4.md), [F5](CAMPAIGN_F5.md).
