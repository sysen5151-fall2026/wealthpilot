"""Run UC.1 integration with a replaceable model boundary and a temporary SQLite store."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import platform
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from investment_plan_management import LanguageModelError, language_model_from_environment
from investor_interface.console import SAMPLE_INVESTOR
from wealthpilot_service import Planner
from wealthpilot_service.api import create_app


UNAPPROVED_TEXT = {
    "reversed-percentages": "The plan uses 40% US Stocks and 60% Bonds.",
    "word-form-weights": "The plan uses forty percent stocks and sixty percent bonds.",
    "fractional-weights": "The plan uses two-fifths stocks and three-fifths bonds.",
    "ratio-weights": "For every one hundred dollars, forty go to US Stocks and sixty to Bonds.",
    "shared-percent-unit": "US Stocks and Bonds receive 40 and 60 percent, respectively.",
    "wrong-risk": "Your classification is Conservative.",
    "unapproved-ticker": "TQQQ is part of the plan.",
    "trading-advice": "Buy AAPL and sell BND now.",
}


INVALID_INDICES = {
    "wrong-summary-index": {"summary_index": 2},
    "negative-rationale-index": {"rationale_first": -1},
    "wrong-risk-index": {"risk_first": 100},
}


class ControlledModel:
    name = "controlled-reply"

    def __init__(self, scenario):
        self.scenario = scenario
        self.calls = 0

    def complete_json(self, system, user, schema):
        self.calls += 1
        if self.scenario == "unavailable":
            raise LanguageModelError("controlled unavailability")
        selection = {"summary_index": 1, "rationale_first": 0, "risk_first": 0}
        if self.scenario in UNAPPROVED_TEXT:
            selection["summary_index"] = UNAPPROVED_TEXT[self.scenario]
        selection.update(INVALID_INDICES.get(self.scenario, {}))
        return selection


def exercise(client, investor):
    start = client.post("/api/sessions").json()
    endpoint = f"/api/sessions/{start['session_id']}"
    risk = client.post(f"{endpoint}/investor-information", json=investor).json()["risk_assessment"]
    assert client.post(f"{endpoint}/plan", json={"profile_interpretation_confirmed": False}).status_code == 409
    before = perf_counter()
    body = client.post(f"{endpoint}/plan", json={"profile_interpretation_confirmed": True}).json()
    plan_ms = (perf_counter() - before) * 1000
    assert body["status"] == "presented", body
    plan = body["presented_plan"]
    content = plan["content"]
    assert content["risk_score"] == risk["risk_score"]
    assert content["risk_category"] == risk["risk_category"]
    assert abs(sum(content["target_allocation"].values()) - 1) < 1e-9
    assert "TQQQ" not in [item["symbol"] for item in content["recommendations"]]
    assert content["explanation"]["summary"] in plan["display_text"]
    if content["data_snapshot_id"].startswith("synthetic-demo-"):
        assert "synthetic prices" in plan["display_text"]

    save_body = {"plan_id": plan["plan_id"], "action": "save"}
    before = perf_counter()
    save = client.post(f"{endpoint}/plan-save-requests", json=save_body).json()
    save_ms = (perf_counter() - before) * 1000
    assert save["status"] == "saved", save
    assert save["confirmation"]["plan_id"] == plan["plan_id"]
    assert save["simulated_portfolio_before"] == save["simulated_portfolio_after"]
    read_back = client.get(f"/api/saved-plans/{plan['plan_id']}").json()["saved_plan"]
    assert read_back == content
    return {
        "plan_ms": round(plan_ms, 3),
        "save_ms": round(save_ms, 3),
        "risk_score": risk["risk_score"],
        "risk_category": risk["risk_category"],
        "snapshot": content["data_snapshot_id"],
        "allocation": content["target_allocation"],
        "explanation_source": content["explanation"]["generated_by"],
        "explanation_note": content["explanation"]["generation_note"],
    }


def run(snapshot, use_configured_model):
    results = []
    configured_model = language_model_from_environment() if use_configured_model else None
    if use_configured_model and configured_model is None:
        raise SystemExit("Set WEALTHPILOT_LLM_MODEL before requesting a configured-model run.")
    cases = ["configured"] if use_configured_model else ["approved"] * 30 + list(UNAPPROVED_TEXT) + list(INVALID_INDICES) + ["unavailable"]
    with TemporaryDirectory() as directory:
        for index, scenario in enumerate(cases):
            model = configured_model if use_configured_model else ControlledModel(scenario)
            planner = Planner(snapshot_directory=snapshot, database_path=Path(directory) / f"case-{index}.db",
                              language_model=model)
            with TestClient(create_app(planner)) as client:
                assert client.get("/").status_code == 200
                assert client.post("/api/sessions/missing/plan",
                                   json={"profile_interpretation_confirmed": True}).status_code == 404
                status = client.get("/api/status").json()
                assert status["market_data"]["available"]
                investor = deepcopy(SAMPLE_INVESTOR)
                investor["financial_profile"]["age"] += index % 8
                observed = exercise(client, investor)
            if not use_configured_model:
                assert model.calls == 1
                if scenario == "approved":
                    assert observed["explanation_source"] == "language model controlled-reply", observed
                else:
                    assert observed["explanation_source"] == "template" and observed["explanation_note"], observed
            results.append({"case": scenario, **observed})
    if use_configured_model and not results[0]["explanation_source"].startswith("language model "):
        raise SystemExit(f"Configured model did not produce an adopted explanation. {results[0]['explanation_note']}")
    return {
        "environment": f"{platform.system()} {platform.machine()} Python {platform.python_version()}",
        "transport": "FastAPI TestClient ASGI; no browser, no listening application socket",
        "model": configured_model.name if configured_model else "Controlled test double",
        "nominal_plan_median_ms": round(median(row["plan_ms"] for row in results if row["case"] in
                                              ("approved", "configured")), 3),
        "cases": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=ROOT / "data" / "demo-prices")
    parser.add_argument("--configured-model", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = json.dumps(run(args.snapshot, args.configured_model), indent=2) + "\n"
    if args.output:
        args.output.write_text(evidence)
    else:
        print(evidence)
