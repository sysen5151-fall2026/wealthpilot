"""Execute the predeclared Chapter 14 UC.1 product and simulation activities."""

import argparse
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
import random
import re
from statistics import median, quantiles
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient
import httpx2

from verify_integration import ROOT, SAMPLE_INVESTOR, run as run_fault_exercise
from historical_analysis import worst_one_year_return
from investment_plan_management import explain_investment_plan
from model_flows import InvestmentRecommendationsAndWeights, PlanMetrics, Recommendation
from system_administration import get_explanation_rules
from wealthpilot_service import Planner
from wealthpilot_service.api import create_app


CRITERIA = ROOT / "evidence/ch14/criteria.json"


def proportion(count, total):
    if not total:
        return None
    fraction = count / total
    z = 1.959963984540054
    scale = 1 + z**2 / total
    center = (fraction + z**2 / (2 * total)) / scale
    margin = z * math.sqrt(fraction * (1 - fraction) / total + z**2 / (4 * total**2)) / scale
    lower = max(0, center - margin) if count else 0.0
    upper = min(1, center + margin) if count < total else 1.0
    return {"count": count, "total": total, "wilson_95": [lower, upper]}


def planned_profiles():
    configurations = [
        ("conservative", 5, "high", "sell_all", "none", "loss_5", "preserve", "unstable"),
        ("cautious", 10, "medium", "sell_some", "a_little", "loss_10", "income", "somewhat_unstable"),
        ("baseline", 25, "low", "hold", "a_little", "loss_20", "balanced", "somewhat_stable"),
        ("growth", 30, "low", "buy_more", "a_lot", "loss_30", "growth", "stable"),
        ("short-horizon", 8, "high", "hold", "some", "loss_20", "balanced", "stable"),
    ]
    for name, horizon, liquidity, *answers in configurations:
        investor = deepcopy(SAMPLE_INVESTOR)
        investor["financial_profile"].update(horizon_years=horizon, liquidity_needs=liquidity)
        investor["risk_questionnaire_responses"].update(
            zip(investor["risk_questionnaire_responses"], answers, strict=True)
        )
        yield name, investor


def audit_loss_explanation(contents, loss_limit):
    explanation = contents["explanation"]
    metrics = contents.get("plan_metrics") or {}
    worst = metrics.get("worst_one_year_return")
    if worst is None:
        return {"conflicts": []}
    conflicts = []
    decision_conflict = False
    legacy_patterns = (
        r"the starting mix lost up to (\d+(?:\.\d+)?)% in one year",
        r"the adjusted mix's worst one-year loss was (\d+(?:\.\d+)?)%",
    )
    rationale = [line for line in explanation["allocation_rationale"]
                 if "one year" in line or "one-year" in line or "benchmark funds" in line]
    historical_line = next((line for line in explanation["historical_evidence"]
                            if "worst one-year result" in line), "")
    selected_result = f"{abs(worst):.1%} {'loss' if worst < 0 else 'gain'}"
    if selected_result not in historical_line or ("went beyond your limit" in historical_line) != (worst < -loss_limit):
        conflicts.append("selected-security loss or limit conclusion disagrees with the plan metrics")
    for line in rationale:
        if "benchmark funds" in line and ("securities selected for your plan" not in line
                                         or not historical_line.startswith("For the selected securities,")):
            conflicts.append("benchmark and selected-security results lack distinct basis labels")
    for line in rationale:
        for pattern in legacy_patterns:
            match = re.search(pattern, line)
            if match and abs(float(match.group(1)) - abs(worst) * 100) > 0.55:
                conflicts.append("benchmark loss and selected-security loss diverge without a basis label")
                if "adjusted mix's" in line or "the mix was kept" in line:
                    benchmark_breach = "That is still above your limit" in line or "the mix was kept" in line
                    decision_conflict |= benchmark_breach != (worst < -loss_limit)
    return {"selected_securities_return": worst, "allocation_rationale": rationale,
            "historical_evidence": explanation["historical_evidence"], "conflicts": conflicts,
            "decision_conflict": decision_conflict}


def observe_trial(client, profile, trial, approved_risks):
    name, investor = profile
    result = {"trial": trial, "profile": name, "checks": {}}
    try:
        start = client.post("/api/sessions").json()
        endpoint = f"/api/sessions/{start['session_id']}"
        risk = client.post(f"{endpoint}/investor-information", json=investor).json()["risk_assessment"]
        premature = client.post(f"{endpoint}/plan", json={"profile_interpretation_confirmed": False})
        before = perf_counter()
        response = client.post(f"{endpoint}/plan", json={"profile_interpretation_confirmed": True})
        result["plan_ms"] = round((perf_counter() - before) * 1000, 3)
        body = response.json()
        plan = body["presented_plan"]
        contents = plan["content"]
        explanation = contents["explanation"]
        text = plan["display_text"]
        risks = explanation["material_risks"]
        risk_shown = bool(risks) and all(item in approved_risks and item in text for item in risks)
        assessment_matches = all(contents[key] == risk[key] for key in ("risk_score", "risk_category"))
        source = explanation["generated_by"]
        source_consistent = source == "template" or source.startswith("language model ")
        snapshot_shown = contents["data_snapshot_id"] == "synthetic-demo-5151-v1" and "synthetic prices" in text
        save_request = {"plan_id": plan["plan_id"], "action": "save"}
        save = client.post(f"{endpoint}/plan-save-requests", json=save_request).json()
        read_back = client.get(f"/api/saved-plans/{plan['plan_id']}").json()["saved_plan"]
        saved = (save["status"] == "saved" and save["confirmation"]["plan_id"] == plan["plan_id"]
                 and read_back == contents and save["simulated_portfolio_before"] == save["simulated_portfolio_after"])
        loss_audit = audit_loss_explanation(contents, risk["max_one_year_loss"])
        faithful = assessment_matches and risk_shown and bool(explanation["allocation_rationale"])
        result.update(
            explanation_source=source,
            fallback_reason=explanation["generation_note"],
            risk_category=risk["risk_category"],
            loss_explanation_audit=loss_audit,
            checks={
                "SR-03": risk_shown,
                "1.4.6": faithful,
                "FR.0": premature.status_code == 409 and body["status"] == "presented" and saved and snapshot_shown,
                "CS6.1.4.1": (faithful and source_consistent and explanation["summary"] in text
                               and not loss_audit["conflicts"]),
                "CS6.1.4.2": (abs(sum(contents["target_allocation"].values()) - 1) <= 1e-9
                               and explanation["summary"] in text and snapshot_shown and saved),
            },
        )
    except (KeyError, TypeError, ValueError, AttributeError, httpx2.HTTPError) as error:
        result["error"] = f"{type(error).__name__}: {error}"
    return result


def observed_arm(client, criteria, mode, transport):
    status = client.get("/api/status").json()
    if status["explanation"]["mode"] != mode:
        raise SystemExit(f"Expected {mode} mode, observed {status['explanation']}")
    profiles = list(planned_profiles())
    approved_risks = set(get_explanation_rules().risk_language.values())
    for index in range(criteria["product_warmups_per_mode"]):
        observe_trial(client, profiles[index % len(profiles)], index + 1, approved_risks)
    trials = criteria["product_trials_per_mode"]
    rows = [observe_trial(client, profiles[index % len(profiles)], index + 1, approved_risks)
            for index in range(trials)]
    timed = [row["plan_ms"] for row in rows if "plan_ms" in row and not row.get("error")]
    threshold = criteria["system_comparison_limit_ms"]
    p95 = quantiles(timed, n=100, method="inclusive")[94] if len(timed) >= 2 else None
    passed_ids = ["SR-03", "1.4.6", "FR.0", "CS6.1.4.1", "CS6.1.4.2"]
    conflicts = sum(bool(row.get("loss_explanation_audit", {}).get("conflicts")) for row in rows)
    adopted = sum(row.get("explanation_source", "").startswith("language model ") for row in rows)
    fallback_count = sum(bool(row.get("fallback_reason")) for row in rows)
    return {
        "mode": mode, "transport": transport, "product_status": status, "trials": trials,
        "modeled_requirements_observed_pass": {key: proportion(sum(row["checks"].get(key, False) for row in rows), trials)
                                               for key in passed_ids},
        "loss_basis_conflicts": conflicts,
        "opposite_loss_limit_decisions": sum(bool(row.get("loss_explanation_audit", {}).get("decision_conflict")) for row in rows),
        "measured_responses": len(timed), "min_ms": min(timed, default=None),
        "median_ms": round(median(timed), 3) if timed else None,
        "p95_ms": round(p95, 3) if p95 is not None else None, "max_ms": max(timed, default=None),
        "at_or_below_10_seconds": proportion(sum(time <= threshold for time in timed), trials),
        "time_comparison_pass": len(timed) == trials and p95 is not None and p95 <= threshold,
        "model_adopted": adopted if mode == "language model" else None,
        "fallbacks_with_reason": fallback_count if mode == "language model" else None,
        "observations": rows,
    }


def simulate_loss_wording(criteria):
    rng = random.Random(criteria["simulation_seed"])
    rows = []
    for trial in range(criteria["simulation_trials"]):
        tolerance = (0.05, 0.10, 0.20, 0.30)[trial % 4]
        if trial % 5 < 2:
            side = -1 if trial % 5 == 0 else 1
            target = -tolerance + side * rng.uniform(0.00001, 0.00049)
        else:
            target = math.exp(rng.gauss(-0.04, 0.24)) - 1
        daily_logs = [rng.gauss(0, 0.012) for _ in range(251)]
        daily_logs.append(math.log1p(target) - math.fsum(daily_logs))
        values = [1.0]
        for log_return in daily_logs:
            values.append(values[-1] * math.exp(log_return))
        observed_worst = worst_one_year_return(values)
        plan = InvestmentRecommendationsAndWeights(
            risk_score=55, risk_category="Moderate", target_allocation={"US Stocks": 1.0},
            recommendations=[Recommendation("VTI", "US Stocks", 1.0)],
            identified_risks=["market_volatility"], data_limitations=[],
            plan_metrics=PlanMetrics("2024-01-02", "2024-12-31", len(values), target, 0.19, observed_worst),
            max_one_year_loss=tolerance, data_snapshot_id="synthetic-ch14-simulation",
        )
        explanation = explain_investment_plan(plan, explanation_rules=get_explanation_rules())
        line = next(text for text in explanation.historical_evidence if "worst one-year result" in text)
        expected_breach = target < -tolerance
        reported_breach = "went beyond your limit" in line
        displayed_result = re.search(r"was (?:a |still a )(\d+(?:\.\d+)?)% (loss|gain)", line)
        amount_and_sign = False
        precision_conflict = False
        if displayed_result:
            amount, sign = displayed_result.groups()
            decimals = len(amount.partition(".")[2])
            amount_and_sign = (amount == f"{abs(target) * 100:.{decimals}f}"
                               and sign == ("loss" if target < 0 else "gain"))
            precision_conflict = (reported_breach and float(amount) <= tolerance * 100
                                  and "before rounding" not in line)
        history_caveat = any("do not predict future results" in text for text in explanation.historical_evidence)
        group = ("just_beyond" if trial % 5 == 0 else "just_within" if trial % 5 == 1 else "other_synthetic")
        rows.append({"trial": trial + 1, "scenario_group": group, "modeled_return": target, "computed_return": observed_worst,
                     "loss_limit": tolerance, "expected_breach": expected_breach, "reported_breach": reported_breach,
                     "numeric_and_conclusion_agree": (abs(target - observed_worst) < 1e-10 and amount_and_sign
                                                      and reported_breach == expected_breach and history_caveat),
                     "printed_precision_conflict": precision_conflict, "shown": line})
    total = len(rows)
    return {
        "seed": criteria["simulation_seed"], "trials": total,
        "assumptions": "252 daily log returns per path, stand-alone fixed-seed teaching scenarios. Forty paths are forced just above the threshold and forty just below it. Frequencies describe the deliberately enriched scenarios only.",
        "losses": proportion(sum(row["modeled_return"] < 0 for row in rows), total),
        "true_breaches": proportion(sum(row["expected_breach"] for row in rows), total),
        "numeric_or_conclusion_mismatches": proportion(sum(not row["numeric_and_conclusion_agree"] for row in rows), total),
        "printed_precision_conflicts": sum(row["printed_precision_conflict"] for row in rows),
        "scenario_groups": {
            group: {"trials": sum(row["scenario_group"] == group for row in rows),
                    "conflicts": sum(row["scenario_group"] == group and row["printed_precision_conflict"] for row in rows)}
            for group in ("just_beyond", "just_within", "other_synthetic")
        },
        "observations": rows,
    }


def compare_plan_presentation(snapshot_directory):
    rows = []
    with TemporaryDirectory() as scratch:
        planner = Planner(snapshot_directory=snapshot_directory, database_path=Path(scratch) / "pilot.db")
        for name, investor in planned_profiles():
            session = planner.start_session()
            planner.submit_investor_information(session.session_id, **investor)
            plan = planner.build_plan(session.session_id, profile_interpretation_confirmed=True)
            recommendations = plan.recommendations
            presentation = plan.presented
            reviewed = plan.snapshot
            saved_before_confirmation = len(planner.saved_plans())
            checks = {
                "allocation": recommendations.target_allocation == reviewed.target_allocation
                == presentation.content["target_allocation"],
                "securities_and_weights": [asdict(item) for item in recommendations.recommendations]
                == [asdict(item) for item in reviewed.recommendations] == presentation.content["recommendations"],
                "plan_identity": recommendations.plan_id == reviewed.plan_id == presentation.plan_id
                == presentation.content["plan_id"],
                "unsaved": saved_before_confirmation == 0,
            }
            rows.append({"profile": name, "checks": checks, "pass": all(checks.values()),
                         "saved_before_confirmation": saved_before_confirmation})
    return {"case": "VT-03", "requirement": "1.2.3", "model_case_id": 327893,
            "scope": "In-process F.5, F.6.2 and SQLite comparison before approval to save; browser UI excluded.",
            "planned": 5, "pass_count": sum(row["pass"] for row in rows), "observations": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=ROOT / "data/demo-prices")
    parser.add_argument("--template-url", help="Optional verified loopback template application")
    parser.add_argument("--language-model-url", help="Optional verified loopback language-model application")
    parser.add_argument("--presentation-only", action="store_true", help="Run the separately baselined VT-03 comparison")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    criteria = json.loads(CRITERIA.read_text())
    started = datetime.now(timezone.utc).isoformat()
    if args.presentation_only:
        result = compare_plan_presentation(args.snapshot)
        result.update(execution_started_utc=started, product_commit=criteria["product_commit"])
        args.output.write_text(json.dumps(result, indent=2) + "\n")
        return
    if args.template_url:
        with httpx2.Client(base_url=args.template_url, timeout=90, trust_env=False) as client:
            template = observed_arm(client, criteria, "template", "loopback HTTP")
    else:
        with TemporaryDirectory() as scratch:
            planner = Planner(snapshot_directory=args.snapshot, database_path=Path(scratch) / "pilot.db")
            with TestClient(create_app(planner)) as client:
                template = observed_arm(client, criteria, "template", "in-process ASGI")
    model = {"status": "not executed", "reason": "No reachable verified loopback model application supplied."}
    if args.language_model_url:
        with httpx2.Client(base_url=args.language_model_url, timeout=90, trust_env=False) as client:
            model = observed_arm(client, criteria, "language model", "loopback HTTP")
    faults = run_fault_exercise(args.snapshot, use_configured_model=False)
    rows = [row for row in faults["cases"] if row["case"] != "approved"]
    results = {
        "execution_started_utc": started, "environment": platform.platform(),
        "original_product_commit": criteria["product_commit"],
        "exercised_checkout_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "criteria_commit": subprocess.check_output(["git", "log", "-1", "--format=%H", "--", str(CRITERIA)],
                                                   cwd=ROOT, text=True).strip(),
        "VT-01_VA-03": {"template": template, "language_model": model},
        "VT-02": {"transport": faults["transport"], "fault_successes": len(rows),
                  "faults_predeclared": criteria["fault_cases"], "observations": rows},
        "VA-02": simulate_loss_wording(criteria),
    }
    args.output.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
