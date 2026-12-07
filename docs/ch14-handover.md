# WealthPilot handover

The handover covers the reviewed UC.1 educational pilot at product commit `aaf38f1b787e3a14580c5da4eb3a049b44a092ae`. The application creates a simulated plan and saves a copy locally when the learner confirms. It supports a local single-operator setup with fictitious learner data. Release support ownership and the independent clean-machine handover run are open.

## Install and start

1. Install Git and Python 3.12. Obtain access to the course repository. The initial package installation requires access to the package index. The seeded template demonstration can run offline after installation.
2. In a macOS terminal or comparable POSIX shell, run the following commands. Use a fresh checkout to preserve an existing working environment.

```sh
git clone https://github.com/sysen5151-fall2026/wealthpilot.git
cd wealthpilot
git checkout --detach aaf38f1b787e3a14580c5da4eb3a049b44a092ae
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt -c constraints-ci.txt
python scripts/seed_demo_prices.py
export WEALTHPILOT_SNAPSHOT_DIRECTORY="$PWD/data/demo-prices"
export WEALTHPILOT_DATABASE="$PWD/data/demo-prices/pilot-handover.db"
unset WEALTHPILOT_LLM_MODEL
python app.py --serve
```

3. Open `http://127.0.0.1:8000` on the same machine. `/api/status` should show the seeded snapshot and template mode. Use the four stages **About you**, **Your answers**, **Your risk profile**, and **Your plan**.
4. Enter the fictitious retirement fixture in the [Chapter 13 runbook](integration-demonstration.md). After confirming the risk profile, look for score 70, the synthetic data notice and a simulated plan. Save with **Save this simulated plan** and reopen it under **Saved plans**. Compare risk, allocation and explanation. Restarting the server clears unsaved sessions. The saved plan remains in the selected SQLite database.
5. Record OS, Python version, checkout, snapshot ID, rules version, result of the save/reopen exercise and any setup obstacle. An independent operator should record their own walkthrough. The current Chapter 14 run exercised the application in process on a Mac using an existing pinned Python environment.

Use `python app.py --no-save` for a console smoke check and `python -m pytest -q -rs` for the full automated suite on a host that allows local socket listeners. The report records current execution separately from the prior CI result.

## Data and explanation dependencies

| Dependency | Source and refresh | If it changes or fails |
| --- | --- | --- |
| Course price fixture | `scripts/seed_demo_prices.py` generates the versioned `synthetic-demo-5151-v1` snapshot. Refresh only through a deliberate fixture change and rerun. | Missing or invalid inputs are screened or can withhold the plan. Changing dates, prices or the eligible universe can change allocations, risk metrics and expected outputs. |
| Authorized historical replay | The optional local X.2 snapshot comes from the acquisition procedure in [environment.md](environment.md). Choose the snapshot explicitly; no automatic runtime refresh happens. Confirm permitted use before preparing or sharing any provider extract. | A missing, invalid or insufficient series changes screening or triggers a data limitation. An invalid snapshot or insufficient common history can prevent plan generation. Regenerate the manifest using the authorized acquisition workflow and preserve the old snapshot for reproducible evidence. |
| Rules | `config/rules.json`, signed-off `WP-RULES-0.2`. Version and reverify a deliberate rule update. | Questionnaire changes alter scores, allocation and expected cases. Changes to allowed text or identifiers can affect warnings and the explanation. |
| Saved plans and simulated portfolio | Local SQLite file from `WEALTHPILOT_DATABASE` or the default `data/wealthpilot.db`. Records change when the learner explicitly saves or approves a simulated change in a separate flow. | Inspect the selected path and permissions when data are missing. Preserve the database with its config and snapshot version before changing setup. Treat a missing save confirmation as an unresolved save until the record is inspected. |

The default deterministic explanation works without a language-model runtime. For the pinned optional model, follow the [local-model instructions](integration-demonstration.md). The app sends scenario facts to a loopback endpoint. It accepts three bounded indices and assembles wording from approved plan facts. Malformed, unsupported, rejected or unavailable model replies use the deterministic template and record a reason. A valid reply can still put a less useful sentence first. Historical results describe the admitted sample. Near a loss limit, a rounded value may look equal to the threshold even when the unrounded value exceeds it. Check the numerical result before drawing a conclusion from that display. The pilot supports educational planning on one machine, with no account sign-in or production deployment controls.

## Operation and support

The handover proposes that one team-designated repository maintainer own the pinned release, rules and runbook, and that the pilot operator handle local sessions and the SQLite file. Confirm named owners before transferring support. At each release, confirm the pinned environment, verify the selected snapshot and rules, rerun the test suite and repeat the learner-facing save/reopen exercise. Recheck timing and fallback after a model or runtime change.

| First likely failure | Response |
| --- | --- |
| The app starts but a plan is withheld because the price snapshot is unavailable or invalid | Check `/api/status`, the snapshot path and manifest. Recreate the demo snapshot or restore the authorized version, then retry with the same fictitious input. |
| The configured model is unreachable, times out or returns a rejected selection | Read the explanation source and reason, confirm the loopback endpoint and model ID, then run in template mode or restore the tested local model setup. |
| SQLite cannot save or the expected saved plan is missing | Check the selected database path, disk space, write permissions and process ownership. Back up the file, inspect the record, and retry only after resolving the storage issue. |

## Retirement and disposition

Stop the application and optional model server. Record the last commit, rules ID, snapshot ID, license and model checksum. Archive approved non-sensitive evidence and configuration records according to the course and project retention decisions. After authorized retention or handoff, remove local pilot databases and backups, working directories, saved-plan exports, inference logs or cached outputs, and unneeded GGUF weights. A saved plan can contain assembled explanation text and fictitious inputs. Apply the same disposition to copies and logs. Retain licensed source data or model weights only where authorized. Verify that the local services are stopped and that the designated custodian can identify the retained deliverables.
