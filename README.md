# WealthPilot

WealthPilot turns a novice investor's goals and risk answers into a simulated investment plan and explains why the plan looks the way it does.

SYSEN 5151, Fall 2026, Team 5: Yicheng Yang and Fangziyue Zhang

[Run WealthPilot](#run-wealthpilot) · [Try the main use case](#try-the-main-use-case) · [Known limits](#known-limits) · [Where things are](#where-things-are)

## Operational Concept

WealthPilot is an **educational investment-planning simulator for novice investors**. It does not connect to a real brokerage account, place real trades, transfer funds, or authorize real investment execution.

An Individual Investor starts a planning session and provides a financial profile, including a stated goal, investment horizon, financial capacity, liquidity needs, investment experience, and hypothetical current holdings. The investor also completes a structured risk questionnaire. WealthPilot uses these inputs to determine a risk score and corresponding risk level.

WealthPilot requests historical market data from a Market Data Provider, determines a target allocation, filters candidate securities, and presents a simulated educational investment plan. The plan includes the target allocation, candidate securities, material risks, and an explanation of how the investor profile and risk assessment influenced the result. The investor confirms the profile interpretation and can request that the simulated plan be saved.

The saved plan remains separate from later simulated portfolio actions. Additional course use cases support simulated recurring planning, simulated portfolio drift/rebalancing review, what-if analysis, and administrative maintenance. A System Administrator manages approved educational baselines and recovery. Market and regulatory conditions constrain the simulator through the Market and Regulatory Environment.

## Run WealthPilot

WealthPilot runs on your own computer, as a Python server and a page in your browser. You need:

- [Git](https://git-scm.com/downloads)
- [Python](https://www.python.org/downloads/) 3.11 or newer (3.12 is the version we test with most)

You do not need an account, an API key or a language model. Once the packages are installed, the app works offline.

**macOS or Linux**, in a terminal:

```bash
git clone https://github.com/sysen5151-fall2026/wealthpilot.git
cd wealthpilot
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -c constraints-ci.txt
.venv/bin/python scripts/seed_demo_prices.py
.venv/bin/python app.py --serve
```

**Windows**, in PowerShell:

```powershell
git clone https://github.com/sysen5151-fall2026/wealthpilot.git
cd wealthpilot
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt -c constraints-ci.txt
.venv\Scripts\python scripts\seed_demo_prices.py
.venv\Scripts\python app.py --serve
```

Open <http://127.0.0.1:8000>. Leave the terminal open while you use the app; Ctrl+C stops it. To start it again later, run only the last command from the `wealthpilot` folder.

- `constraints-ci.txt` pins the version of every package.
- `seed_demo_prices.py` creates the sample prices in `data/demo-prices/`. They are synthetic and come from a fixed random seed, so you should see the same numbers as below.
- On macOS you can instead double-click `Launch_WealthPilot.command` in the cloned folder. It runs the same steps and needs Python 3.12.
- `app.py` without `--serve` runs the use case once in the terminal with a sample investor.

## Try the main use case

This is UC.1, from a first visit to a saved plan. It takes about five minutes. Choose **Start planning** and enter this fictional investor:

| Page | Enter |
| --- | --- |
| About you | Goal: Retirement<br>Years until you need the money: 25<br>Cash available to invest: 25000<br>Monthly contribution: 500<br>Annual income: 85000<br>Age: 34<br>How likely you are to need this money early: Unlikely<br>Add a holding: VTI, 5000 |
| Your answers | If your portfolio fell 20%: Hold and wait<br>Investing experience: A little<br>Largest one-year loss: 20%<br>What matters most: Balanced growth<br>Income: Somewhat stable |

You should see:

1. **Your risk profile:** a score of 70, Moderately Aggressive. Choose **Yes, build my plan**.
2. **Your plan:** a simulated $30,000 plan with 46% US stocks, 19% international stocks, 30% bonds and 5% cash. Below it are the reasons, the risks, what the past data show, and a note that the prices are synthetic.
3. Choose **Save this simulated plan**. The page confirms the save and shows that your cash and your VTI holding did not change.
4. **Saved plans**, at the top of the page, opens the plan again.

<img src="docs/images/plan-page.png" width="520" alt="The plan page for this investor: a bar with 46% US stocks, 19% international stocks, 30% bonds and 5% cash, above the table of securities">

To see what the app does without price data, rename the folder `data/demo-prices` and reload the page. It says that plans can't be built and why, and it does not make up numbers. Rename the folder back to continue.

## Optional: a local language model

By default, the explanation in the plan comes from a fixed template ([ADR-0002](docs/adr/0002-explanation-deployment.md)). With a language model running on the same computer, the model chooses which approved sentences come first. It cannot change the numbers or add text of its own. If its reply is invalid or it is not running, the app uses the template and says so at the bottom of the plan.

The [integration runbook](docs/integration-demonstration.md) has the exact model, download, checksum and commands we used on macOS.

## Tests

```bash
.venv/bin/python -m pytest -q
```

On Windows, use `.venv\Scripts\python -m pytest -q`. All 153 tests should pass in under a minute. They use temporary folders and leave your saved plans alone.

[GitHub Actions](https://github.com/sysen5151-fall2026/wealthpilot/actions) runs the tests on every push. For every pull request and every change to `main`, it also repeats the setup above on new macOS, Windows and Linux machines.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| `python3` or `py` is not found | Try `python` instead. If that is missing too, install Python and open a new terminal. |
| `ResolutionImpossible` while installing | Python is older than 3.11. Check with `python3 --version` (Windows: `py --version`). Install a newer one, delete the `.venv` folder, and repeat from the third command. |
| "Plans can't be built yet" on the start page | The sample prices are missing. Run the fifth command and reload the page. |
| An error about binding to `127.0.0.1`, port 8000 | Another program is using the port. Add `--port 8080` to the last command and open <http://127.0.0.1:8080>. |
| "WealthPilot's server is not responding", or "This planning session has ended" | The server stopped or restarted. Start it again and choose **Start planning**. The same browser tab still has your answers. |

## Known limits

- **The prices are synthetic.** Returns and losses in the plan do not describe real markets. [environment.md](docs/environment.md) explains how to use a real price file that you are allowed to use.
- **The rules are for teaching.** They are not investment advice, and no financial professional has reviewed them. An AI assistant proposed the values in `config/rules.json`; the team reviewed them and signed them off on 26 November 2026.
- **Only UC.1 is complete.** Comparing a saved plan with a different monthly contribution, approving a simulated portfolio change, and restoring a baseline are prototypes. Simulated recurring planning (UC.2) is not built.
- **No real novices have tested it yet.** The acceptance tests for understanding and ease of use run AI-written role scripts against the app ([SPEC.md](SPEC.md) describes the method). They do not show that people understand the plan.
- **A language model can still choose badly.** The app rejects an invalid reply, but it cannot tell when a valid one puts a less helpful sentence first.
- **It is made for one person on one computer.** There is no sign-in, so anyone who can open the page can see every saved plan. Read [deployment.md](docs/deployment.md) before hosting it.
- **Data stay on your disk.** Saved plans are in `data/wealthpilot.db`. Submitting your answers also stores the cash and holdings you entered, even if you never save a plan. Delete the file to remove them. Restarting the server ends any unfinished session.

## Where things are

| Looking for | Open |
| --- | --- |
| Needs, requirements, acceptance criteria, data and model contracts | [SPEC.md](SPEC.md) |
| Each need traced to requirements, functions, code and tests | [docs/integration-traceability.md](docs/integration-traceability.md) |
| The code behind each step of UC.1, and each HTTP route | [docs/walking-skeleton.md](docs/walking-skeleton.md), [docs/route-table.md](docs/route-table.md), [contracts/api-v1.yaml](contracts/api-v1.yaml) |
| Verification results and how to repeat them | [evidence/ch14/README.md](evidence/ch14/README.md) |
| Operation, support and retirement | [docs/ch14-handover.md](docs/ch14-handover.md) |
| Architecture decisions | [docs/adr/](docs/adr/) |
| Risks | [docs/risks.md](docs/risks.md) |
| The reason for each rule value | [docs/rules-rationale.md](docs/rules-rationale.md) |
| Tools, versions and data source | [docs/environment.md](docs/environment.md) |
| How AI assistants were used | [docs/prompt-log.md](docs/prompt-log.md) |

| Folder | What it does |
| --- | --- |
| `frontend/` | The pages in the browser |
| `wealthpilot_service/` | C.0: runs the steps in order (`pipeline.py`), serves the HTTP API (`api.py`), stores data (`storage.py`) |
| `investor_interface/` | F.1: collects the investor's information |
| `risk_engine/`, `allocation_engine/` | F.2: risk score. F.3: target allocation |
| `screening_engine/`, `portfolio_construction_engine/` | F.4: candidate securities. F.5: weights |
| `investment_plan_management/` | F.6.1 to F.6.5: explain, present and save the plan |
| `market_data_provider/`, `system_administration/` | X.2: reads and checks the price file. X.3: loads `config/rules.json` |
| `model_flows/`, `historical_analysis/` | One class per flow on the first-level IDEF0; calculations shared by F.3 to F.5 |
| `tests/` | Tests, named after the requirements they check |

The F, C and X numbers are the functions and assets in the Innoslate model. They appear in the code and documents, not in the product.
