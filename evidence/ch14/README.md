# Chapter 14 verification evidence

The product under review is `aaf38f1b787e3a14580c5da4eb3a049b44a092ae`. The local criteria were fixed in `e138ab3` before the December 7 activities. The native [Chapter 14 verification requirements](https://cloud.innoslate.com/cornell/p/813/documents/327895) document holds the selected eight, and [TS-14](https://cloud.innoslate.com/cornell/p/813/test-center/327894) contains seven Chapter 14 cases and the earlier RA-T1. FR.0 was a candidate in the original Git criteria. The model uses 1.2.3 for the direct N-08 functional trace and prospectively defined VT-03 before running it. Retain the original run unchanged.

- `criteria.json` contains the pre-run criteria and methods. Its phrase “unsupported rationale factors” in VA-01 refers to explaining two rationale factors without facilitator prompting, as specified in SPEC.md and the pilot protocol.
- `verification.json` contains observations and summaries for the template, fault and simulation activities. This file preserves the original template-only results. Earlier real-model results retain their Chapter 13 scope.
- `VT-03.json` records five passed F.5-to-F.6.2 template comparisons with no saved-plan records before authorization. Reproduce with `python scripts/verify_ch14.py --presentation-only --output VT-03-local.json`.
- `pytest-summary.json` records the 153 collected cases and the environmental setup errors from the rerun.

- [Corrected Mac run](live-20261208T033834Z-zTQZ1Q/ch14-two-arm-result.json) executed the real pinned model and template over HTTP, with five warm-ups and 100 measured requests per arm. Both arms recorded zero loss-basis conflicts and 100/100 responses within 10 s. The actual-model arm adopted the model response for all 100 trials. [Automated test report](live-20261208T033834Z-zTQZ1Q/pytest.xml) records 153 passing tests, with zero failures or errors.
- [VA-04](VA-04.json) records 100 November template-mode UC.1 simulation observations. The modeled mean, sample standard deviation and inclusive p95 were 68.73 ms, 27.34 ms and 117.53 ms. The comparison with 10 s uses the archived observations retrospectively. VA-03 is separate operating endpoint evidence.

## Reproduce the executable evidence

Install Python 3.12 and the pinned dependencies using the [handover](../../docs/ch14-handover.md). Check out the Chapter 14 evidence branch containing the criteria and runner. The recorded run used the corrected checkout identified in the result JSON. Use `bash scripts/ch14-mac-live.sh` on a Mac with the pinned runtime and GGUF, or pass the path of a Python environment containing the project dependencies. Successful runs retain results in a uniquely named subdirectory here.

```sh
python scripts/seed_demo_prices.py
python scripts/verify_ch14.py --output ch14-local-result.json
python -m pytest -q -rs
```

This runs the template against a temporary ASGI instance, exercises the controlled fault cases, and reproduces the Monte Carlo analysis. On a host that can listen on loopback, run the template application in one terminal and the actual-model application in a second, with distinct ports and disposable SQLite databases. Start the verified model using the [Chapter 13 runbook](../../docs/integration-demonstration.md). Run both applications before the two-arm benchmark, and preserve the raw results in a new file.

```sh
python scripts/verify_ch14.py \
  --template-url http://127.0.0.1:18081 \
  --language-model-url http://127.0.0.1:18080 \
  --output ch14-two-arm-result.json
```

Record transport, Python version, actual model hash and runtime, warm-up count, cache settings, hardware, elapsed times and fallback observations. The endpoint comparison excludes browser rendering. Run any separate workflow and workload required by NFR-01 and record the full boundary before deciding its status. The [novice pilot protocol](../../docs/ch14-pilot-protocol.md) records how to gather the separate human evidence.

## Baseline findings and corrected template retest

NC-14-01 affects the displayed comparison near an entered loss limit. Trial 1 showed a 5.0% displayed loss against a 5% limit and stated that the limit had been exceeded. The underlying computed loss was 5.0128%. The criterion of zero contradictory displays failed, with 40 conflicts in 200 deliberately enriched paths. Preserve that evidence. A corrective release should disambiguate rounded boundary comparisons, repeat the same seeded analysis and document the disposition against the original criterion.

NC-14-02 is the separate loss-basis defect. F.3 measured class benchmark funds and F.5 measured the securities in the final plan. The original screen described the benchmark's 19% and the final plan's 21.5% as if they were one estimate. The unmodified product failed the stricter review in 60 of 100 template cases. Forty cases had opposite apparent limit conclusions and another 20 used unclear bases but agreed on the conclusion. The correction labels both bases and uses selected holdings for the displayed plan risk. The corrected template retest found zero basis conflicts in 100 requests. Review evidence is in `review-baseline.json` and `review-retest.json`.

NC-14-01 is a forced boundary outcome. Before the correction, all 40 paths intentionally placed just beyond the limit displayed conflicting rounded wording. The 40 just within and 120 other paths had zero such conflicts. The same groups had zero conflicts after the correction. These counts do not estimate a portfolio or user-session probability. Both non-conformances retain their original failed status for the original product. The corrected loopback run exercised both modes. The full browser-display timing condition remains open.
