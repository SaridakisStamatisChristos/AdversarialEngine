# Performance and reproducibility

![Measured resource use](graphics/performance.svg)

## v1.0 exact candidate — observed Linux runner

Source: [G5 resource workflow](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697053), job 141680268175, exact candidate 5df67d9fd23eeae5c8006a2d36293f59e25866ce. Three isolated trials per case.

| Workload | Median wall time | Peak self RSS | Peak waited-child RSS |
|---|---:|---:|---:|
| One million fictional observations | 1,056.275 ms | 24,692 KiB | 24,692 KiB |
| 100,000-value exact robust summary | 367.656 ms | 42,040 KiB | 0 |
| C5 evidence and SQLite roundtrip | 36.904 ms | 24,680 KiB | 0 |

All nine trials passed the 120-second and 512 MiB per measured process ceilings and repeated identical output hashes within each workload. These generous ceilings are acceptance gates, not latency SLAs or hard quotas. Parent and child high-water marks must not be added as a simultaneous memory measurement. Wall time excludes the parent orchestration startup but includes the actual named workload. CPU and environment metadata are retained in the CI resource artifact.

## Historical G3 resource profile

The earlier G3 run has its own preserved [observed ledger](evidence/G3-resource-observed.json). Its medians were 856.211 ms, 310.037 ms and 19.721 ms. Do not compare separate CI hosts or runs as a regression or speedup claim. The evidence-roundtrip digest changes with engine version by design.

## Native paired E5 profile

Historical E5 compared serial native scalar kernels with one combined summary under the same host, binary and inputs; one warmup, five measured trials, alternating pair order. Six measured kernel improvements ranged approximately 1.27×–4.13×. For the 100,000-value mixed case, the serial native kernel median was 20.662414 ms and combined summary 6.261689 ms (approximately 3.30×). Four scalar CLI invocations took 250.483757 ms versus one summary invocation 64.756457 ms.

These are historical same-host paired results, not claims of universal native superiority. The smallest measured end-to-end native workload was slower than Python. Python comparisons used four scalar calls, not the Python combined summarize API. No multicore acceleration claim.

Original [E4 ledger](evidence/E4-baseline-observed.json), [E5 ledger](evidence/E5-paired-observed.json), and [E5 method](CAMPAIGN_E5.md) are preserved.

## Reproduce locally

```sh
python tools/resource_profile.py --output resource-results.json
```

Use a fresh output path and record CPU, Python version, operating system and power/load conditions. This resource profiler is Linux-specific. Native measurement commands are defined in the [native-profile workflow](../.github/workflows/native-profile.yml). Keep raw trials, not only the median. Compare paired runs on the same hardware with identical inputs and correctness gates before making speedup claims.
