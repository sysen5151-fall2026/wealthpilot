# Environment

- **Language / version:** Python 3.12 (CI); Python 3.13 on the development Mac
- **Runtime:** local virtual environment. `python app.py --serve` starts a FastAPI 0.161.1 app on uvicorn 0.53.0 at http://127.0.0.1:8000; saved plans and simulated portfolios are kept in SQLite (`data/wealthpilot.db`, Python standard library). The browser front end (`frontend/`) loads no outside scripts or fonts.
- **Model runner:** LM Studio (local, OpenAI-compatible API, default `http://localhost:1234/v1`), optional
- **Pilot explanation mode:** on-host deterministic template under [ADR-0002](adr/0002-explanation-deployment.md). An optional configured model uses a loopback endpoint with redirects disabled.
- **Editor:** VS Code
- **Assistants used in project work:** Claude Code (Chapter 1 scaffold); ChatGPT (Task 2 requirements/repository review and UC.1 walking-skeleton alignment); Claude, claude-opus-5-5 (F.6 code on 2026-11-03, the UC.1 browser app on 2026-11-04, the rules review on 2026-11-05)

## Historical market data provider

This section records the actual provider and endpoint, as the SPEC.md Historical Market Data Contract requires.

- **Provider:** Yahoo Finance, read through the open-source `yfinance` library, version 1.7.0, which is not affiliated with Yahoo.
- **Endpoint:** `scripts/fetch_price_snapshot.py` calls `yfinance.Ticker(symbol).history(start, end, interval="1d", auto_adjust=True, actions=False)`. yfinance 1.7.0 requests `https://query2.finance.yahoo.com/v8/finance/chart/{symbol}`, according to the library source (`yfinance/const.py`, `yfinance/scrapers/history.py`).
- **Field mapping:**

  | Contract field | Source |
  | --- | --- |
  | `symbol` | The requested ticker |
  | `date` | The trading date of each daily bar, as an ISO 8601 date |
  | `adjusted_close` | `Close` with `auto_adjust=True`, which yfinance replaces with Yahoo's adjusted close (split- and dividend-adjusted) |

  Rows with a missing or non-positive close are skipped and counted in the manifest, never filled in.
- **Course demo:** `python scripts/seed_demo_prices.py` generates `synthetic-demo-5151-v1` under `data/demo-prices/` (10,080 synthetic rows across eight symbols). This is the default and is disclosed on the plan. No external feed is called.
- **Authorized local replay:** the optional `scripts/fetch_price_snapshot.py` downloader writes to ignored `data/prices/`. Set `WEALTHPILOT_SNAPSHOT_DIRECTORY` to the chosen local directory. The application verifies the manifest SHA-256 and remains offline at runtime.
- **Terms of use:** [yfinance](https://github.com/ranaroussi/yfinance/blob/main/README.md) describes Yahoo Finance API access as personal-use and refers users to [Yahoo’s terms](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) for rights in downloaded data. Redistribution permission was not established. The Yahoo CSV and manifest were removed from the current Git tree and their default local path is ignored. Earlier public commits retain the previous snapshot.

## Current implementation status

UC.1 runs in Chrome with the seeded snapshot and local llama.cpp model documented in [the demonstration](integration-demonstration.md). F.6.1 resolves validated indices into approved text. F.6.4 saves to SQLite. The tested target is Python 3.12 with pinned dependencies. See [the canonical traceability matrix](integration-traceability.md) for verification scope, including the distinction between scripted coursework trials and human comprehension or usability.
