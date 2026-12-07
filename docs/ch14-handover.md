# WealthPilot handover

The handover covers the UC.1 course pilot. The reviewer reports that the template setup commands ran on a clean Linux machine. The corrected explanation was then checked in process on macOS. Use the Chapter 14 correction when repeating the handover. The application supports one local operator and fictitious learner data.

## Install and start

1. Install Git and Python 3.12. Obtain access to the course repository. The initial package installation requires access to the package index. The seeded template demonstration can run offline after installation.
2. In a macOS terminal or comparable POSIX shell, run the following commands. Use a fresh checkout to preserve an existing working environment.

```sh
git clone https://github.com/sysen5151-fall2026/wealthpilot.git
cd wealthpilot
git switch ch14-verification-validation-transition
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
4. Enter the fictitious retirement fixture in the [Chapter 13 runbook](integration-demonstration.md). After confirming the risk profile, look for score 70, the synthetic data notice and a simulated plan. Save with **Save this simulated plan** and reopen it under **Saved plans**. Compare risk, allocation and explanation. Restarting the server clears unsaved sessions. The saved plan remains in the selected SQLite database. Submission already writes simulated portfolio state, so a run without a saved plan can still leave local SQLite records.
5. Record OS, Python version, checkout, snapshot ID, rules version, result of the save/reopen exercise and any setup obstacle. An independent operator should record their own walkthrough. The current Chapter 14 run exercised the application in process on a Mac using an existing pinned Python environment.

Use `python app.py --no-save` for a console smoke check and `python -m pytest -q -rs` for the full automated suite on a host that allows local socket listeners. The report records current execution separately from the prior CI result.

## Data and explanation dependencies

| Dependency | Source and refresh | If it changes or fails |
| --- | --- | --- |
| Course price fixture | `scripts/seed_demo_prices.py` generates the versioned `synthetic-demo-5151-v1` snapshot. Refresh only through a deliberate fixture change and rerun. | Missing or invalid inputs are screened or can withhold the plan. Changing dates, prices or the eligible universe can change allocations, risk metrics and expected outputs. |
| Authorized historical replay | The optional local X.2 snapshot comes from the acquisition procedure in [environment.md](environment.md). Choose the snapshot explicitly; no automatic runtime refresh happens. Confirm permitted use before preparing or sharing any provider extract. | A missing, invalid or insufficient series changes screening or triggers a data limitation. An invalid snapshot or insufficient common history can prevent plan generation. Regenerate the manifest using the authorized acquisition workflow and preserve the old snapshot for reproducible evidence. |
| Rules | `config/rules.json`, signed-off `WP-RULES-0.2`. Version and reverify a deliberate rule update. | Questionnaire changes alter scores, allocation and expected cases. Changes to allowed text or identifiers can affect warnings and the explanation. |
| Saved plans and simulated portfolio | Local SQLite file from `WEALTHPILOT_DATABASE` or the default `data/wealthpilot.db`. Submitting investor information records simulated cash and holdings in SQLite under the session ID. An explicit save writes a separate reviewed-plan record, leaving the simulated portfolio unchanged. A separate approved simulated change can update the portfolio state. | Inspect the selected path and permissions when data are missing. Preserve the database with its config and snapshot version before changing setup. Treat a missing save confirmation as an unresolved save until the record is inspected. |

The default deterministic explanation works without a language-model runtime. For the pinned optional model, follow the [local-model instructions](integration-demonstration.md). The app sends scenario facts to a loopback endpoint. It accepts three bounded indices and assembles wording from approved plan facts. Malformed, unsupported, rejected or unavailable model replies use the deterministic template and record a reason. A valid reply can still put a less useful sentence first. Historical results describe the admitted sample. The explanation identifies the asset-class benchmark comparison and the historical return of the final selected securities separately. A displayed loss that appears equal to the chosen limit includes a before-rounding note when its unrounded value exceeded the limit. The pilot supports educational planning on one machine, with no account sign-in or production deployment controls.

## Operation and support

Proposed handover maintainers are Yicheng Yang and Fangziyue Zhang, subject to their acceptance. The maintainers own the pinned release, rules and runbook. The pilot operator handles local sessions and the SQLite file. At each release, confirm the pinned environment, verify the selected snapshot and rules, rerun the test suite and repeat the learner-facing save/reopen exercise. Recheck timing and fallback after a model or runtime change.

| First likely failure | Response |
| --- | --- |
| The app starts but a plan is withheld because the price snapshot is unavailable or invalid | Check `/api/status`, the snapshot path and manifest. Recreate the demo snapshot or restore the authorized version, then retry with the same fictitious input. |
| The configured model is unreachable, times out or returns a rejected selection | Read the explanation source and reason, confirm the loopback endpoint and model ID, then run in template mode or restore the tested local model setup. |
| SQLite cannot save or the expected saved plan is missing | Check the selected database path, disk space, write permissions and process ownership. Back up the file, inspect the record, and retry only after resolving the storage issue. |

## Retirement and disposition

Stop the application and optional model server. Record the last commit, rules ID, snapshot ID, license and model checksum. Archive approved non-sensitive evidence and configuration records according to the course and project retention decisions. After authorized retention or handoff, remove local pilot databases and backups, working directories, saved-plan exports, inference logs or cached outputs, and unneeded GGUF weights. A saved plan can contain assembled explanation text and fictitious inputs. Apply the same disposition to copies and logs. Retain licensed source data or model weights only where authorized. Verify that the local services are stopped and that the designated custodian can identify the retained deliverables.
