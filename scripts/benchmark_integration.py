"""Time configured-model UC.1 plan generation over a running loopback HTTP server."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import platform
from statistics import median, quantiles

import httpx2

from verify_integration import SAMPLE_INVESTOR, exercise


def measure(client, warmups, trials):
    status = client.get("/api/status").json()
    if status["explanation"]["mode"] != "language model":
        raise SystemExit("Start WealthPilot with a configured real model before measuring.")
    profiles = []
    for years, contribution in ((15, 250), (20, 350), (25, 500), (30, 650), (35, 750)):
        investor = deepcopy(SAMPLE_INVESTOR)
        investor["financial_profile"].update(horizon_years=years, monthly_contribution=contribution)
        profiles.append(investor)

    for index in range(warmups):
        exercise(client, profiles[index % len(profiles)])
    observations = [
        {"trial": index + 1, "profile": index % len(profiles) + 1, **exercise(client, profiles[index % len(profiles)])}
        for index in range(trials)
    ]
    times = [row["plan_ms"] for row in observations]
    p95 = quantiles(times, n=100, method="inclusive")[94]
    adopted = sum(row["explanation_source"].startswith("language model ") for row in observations)
    return {
        "environment": f"{platform.system()} {platform.machine()} Python {platform.python_version()}",
        "model": status["explanation"]["model"],
        "snapshot": status["market_data"]["snapshot_id"],
        "scope": "Sequential POST /plan from confirmation to parsed HTTP response. Browser rendering and save excluded.",
        "cache": "Normal server prompt caching enabled. Five predetermined profiles rotated.",
        "warmups": warmups,
        "trials": trials,
        "model_adopted": adopted,
        "fallbacks": trials - adopted,
        "median_ms": round(median(times), 3),
        "p95_ms": round(p95, 3),
        "min_ms": min(times),
        "max_ms": max(times),
        "counts_at_or_below_ms": {str(limit): sum(time <= limit for time in times) for limit in (2000, 10000)},
        "observations": observations,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--warmups", default=5, type=int)
    parser.add_argument("--trials", default=30, type=int)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.warmups < 5 or args.trials < 30:
        parser.error("Use at least five warm-up calls and 30 measured calls.")
    with httpx2.Client(base_url=args.base_url, timeout=90, trust_env=False) as client:
        result = measure(client, args.warmups, args.trials)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"{result['model_adopted']}/{result['trials']} adopted, "
          f"median {result['median_ms']} ms, p95 {result['p95_ms']} ms")
