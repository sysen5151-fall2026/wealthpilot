# Chapter 14 verification evidence

The product under review is `aaf38f1b787e3a14580c5da4eb3a049b44a092ae`. The local criteria were fixed in `e138ab3` before the December 7 activities. The native [Chapter 14 verification requirements](https://cloud.innoslate.com/cornell/p/813/documents/327895) document holds the selected eight, and [TS-14](https://cloud.innoslate.com/cornell/p/813/test-center/327894) contains six new cases and the earlier RA-T1. FR.0 was a candidate in the original Git criteria. The model uses 1.2.3 for the direct N-08 functional trace and prospectively defined VT-03 before running it. Retain the original run unchanged.

- `criteria.json` contains the pre-run criteria and methods. Its phrase “unsupported rationale factors” in VA-01 refers to explaining two rationale factors without facilitator prompting, as specified in SPEC.md and the pilot protocol.
- `verification.json` contains observations and summaries for the template, fault and simulation activities. The review records the 100-trial live-model arm as unexecuted. Earlier real-model results retain their Chapter 13 scope.
- `VT-03.json` records five passed F.5-to-F.6.2 template comparisons with no saved-plan records before authorization. Reproduce with `python scripts/verify_ch14.py --presentation-only --output VT-03-local.json`.
- `pytest-summary.json` records the 153 collected cases and the environmental setup errors from the rerun.

## Reproduce the executable evidence

Install Python 3.12 and the pinned dependencies using the [handover](../../docs/ch14-handover.md). Check out the Chapter 14 evidence branch containing the criteria and runner. The harness adds to the pinned product sources without changing them.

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

## Open non-conformance

NC-14-01 affects the displayed comparison near an entered loss limit. Trial 1 showed a 5.0% displayed loss against a 5% limit and stated that the limit had been exceeded. The underlying computed loss was 5.0128%. The criterion of zero contradictory displays failed, with 40 conflicts in 200 deliberately enriched paths. Preserve that evidence. A corrective release should disambiguate rounded boundary comparisons, repeat the same seeded analysis and document the disposition against the original criterion.
