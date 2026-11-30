# v1.0.0 engineering acceptance record

![Verification summary](graphics/assurance.svg)

**Disposition:** accepted for the defined offline single-owner engineering scope; merged into main. No public release or license authorization.

| Identifier | Value |
|---|---|
| PR | [#26](https://github.com/SaridakisStamatisChristos/AdversarialEngine/pull/26) |
| Candidate head | 5df67d9fd23eeae5c8006a2d36293f59e25866ce |
| CI checkout | 00c7b6ad72e694b93797d48f81899276d8dd1d0f |
| Tested tree | 097ec988ce2eb1c3030d45676d8a79544f2065c6 |
| Merged main | 0978b249a7163ce93d24c6f3119fec0684da597a |
| Workflow/job verification | 21/21 workflows, 59/59 required jobs successful |
| Source tree comparison | exact equality |

The candidate manifest log explicitly identified the tested tree, version and 59-job inventory. The merge result tree equals that tested tree. Separate postmerge runs were not inspected for this record. The documentation expansion is a later source tree and must not be confused with the accepted baseline.

## Observed workflow inventory

| Workflow | Run | Jobs |
|---|---:|---:|
| Release candidate integrity and compatibility | [46368697205](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697205) | 1/1 |
| Scientific bundle verification | [46368697203](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697203) | 1/1 |
| Robust estimation and mathematical bounds | [46368697024](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697024) | 1/1 |
| Frozen corpus benchmark | [46368697148](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697148) | 1/1 |
| Fixed aggregate defensive diagnostics | [46368697185](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697185) | 1/1 |
| Aggregate measurement quality | [46368697104](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697104) | 1/1 |
| Information theory verification | [46368697362](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697362) | 1/1 |
| Replicated scientific evaluation | [46368697169](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697169) | 1/1 |
| Mathematical evidence consolidation | [46368697295](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697295) | 1/1 |
| Robust evidence and independent crosschecks | [46368697034](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697034) | 1/1 |
| Statistical inference verification | [46368697061](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697061) | 1/1 |
| Laboratory calibration verification | [46368697074](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697074) | 1/1 |
| Native frozen baseline profiling | [46368696999](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368696999) | 1/1 |
| Offline research studio verification | [46368697307](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697307) | 7/7 |
| Adversarial verification and targeted mutations | [46368697276](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697276) | 7/7 |
| Offline package installation and integrity | [46368697209](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697209) | 6/6 |
| Robust statistics verification | [46368697330](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697330) | 1/1 |
| Evidence portability verification | [46368697163](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697163) | 6/6 |
| Offline resource and reliability assurance | [46368697053](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697053) | 7/7 |
| Reference engine verification | [46368697172](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697172) | 7/7 |
| Native exact measurement verification | [46368697261](https://github.com/SaridakisStamatisChristos/AdversarialEngine/actions/runs/46368697261) | 5/5 |

All names and job counts were compared to the frozen release policy, and each required job's completed/success status was inspected. The acceptance tool itself passed its synthetic negative tests; this record is based on actual retrieved CI metadata and log inspection, not on synthetic snapshots.

## Specific evidence

- Candidate job 141680268242 emitted the exact source tree and required inventory.
- Mutation job 141680268414 explicitly reported 10 kills, original and restored baselines passing; zero survivors and invalid mutants in the selected set.
- Resource job 141680268175 reported all nine trials passing; see [BENCHMARKS.md](BENCHMARKS.md).
- All six packaging jobs succeeded; observed Ubuntu Python 3.11 package smoke log (job 141680268477) reported wheel adversarial_engine-1.0.0-py3-none-any.whl, 40 members, clean install, exact worker, HTTP and byte-identical evidence. Its wheel SHA-256 was 6d2e603c994cc98fde2d3f462ea13e95f2321e2d0fdb579d98e09f066f095d9f. That hash identifies that wheel only, not all builds.

## Residual limitations

The acceptance gates establish documented bounded functionality, not comprehensive certification. Fixed fictional corpus, selected mutation coverage, Linux-only observed resource metrics, synchronous local validation, unsigned evidence, no hostile-local-process security guarantee, no power-loss certification, optional trusted native binary, and no commercial/enterprise or real-service effectiveness claim. The owner has not authorized a distribution license or release tag.
