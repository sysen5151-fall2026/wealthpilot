"""F.6.1 Explain Investment Plan, performed by C.6.1 Explanation Engine.

Satisfies CS6.1.4.1; also CS6.1.1.1, CS6.1.1.2, CS6.1.2.1, SR-02 and SR-03.

ICOM from the second-level IDEF0 of F.6:
    input      Investment Recommendations and Weights (from F.5, over EF.15)
    control    Explanation Rules (from X.3, over EF.14)
    output     Investment Plan Explanation (to F.6.2 over IF.6.1, to X.1 over EF.16)
    mechanism  C.6.1 Explanation Engine, optionally with a local language model

The two paths of the SPEC.md Model Response Contract:

- The deterministic template always runs. It explains the plan from the
  evidence carried in the flow: the risk score and the answers that moved it
  most, the constraints that changed the starting mix, the holdings in each
  asset class, the planning inputs, and what the historical sample shows.
- A configured language model chooses an approved opening and an order for the
  plan's verified rationale. The application validates every returned sentence
  before rendering it and falls back to the deterministic template on failure.
"""

import json
from dataclasses import replace

from .io_types import (
    ExplanationRules,
    InvestmentPlanExplanation,
    InvestmentRecommendationsAndWeights,
)
from .language_model import LanguageModel, LanguageModelError

RESPONSE_FIELDS = ("summary", "allocation_rationale", "material_risks", "data_limitations", "scope_notice")
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "allocation_rationale": {"type": "array", "items": {"type": "string"}},
        "material_risks": {"type": "array", "items": {"type": "string"}},
        "data_limitations": {"type": "array", "items": {"type": "string"}},
        "scope_notice": {"type": "string"},
    },
    "required": list(RESPONSE_FIELDS),
    "additionalProperties": False,
}


def explain_investment_plan(
    recommendations_and_weights: InvestmentRecommendationsAndWeights,
    *,
    explanation_rules: ExplanationRules,
    language_model: LanguageModel | None = None,
) -> InvestmentPlanExplanation:
    """Explain how the investor's profile and risk assessment led to this plan, and its risks.

    Raises ValueError if the plan has no identified risk, if a risk has no
    novice-language wording in the rules, or if the template text breaks a rule.
    """
    plan = recommendations_and_weights
    rules = explanation_rules
    template = _template_explanation(plan, rules)
    _check_wording(template, rules)
    if language_model is None:
        return template

    facts = contract_input(plan, rules, template)
    approved = {
        "summary": (template.summary, "This educational exercise uses the following simulated allocation. "
                                      + template.summary),
        "allocation_rationale": template.allocation_rationale,
        "material_risks": template.material_risks,
        "data_limitations": template.data_limitations,
        "scope_notice": template.scope_notice,
    }
    facts["approved_output"] = approved
    try:
        response = language_model.complete_json(SYSTEM_PROMPT, json.dumps(facts), RESPONSE_SCHEMA)
    except LanguageModelError as error:
        return replace(template, generation_note=f"The language model was not used: {error}")
    problem = response_problem(response, approved)
    if problem:
        return replace(template, generation_note=f"The language model's response was rejected: {problem}.")
    return InvestmentPlanExplanation(
        plan_id=plan.plan_id,
        rules_version=rules.version,
        summary=response["summary"],
        allocation_rationale=response["allocation_rationale"],
        material_risks=response["material_risks"],
        data_limitations=list(plan.data_limitations),
        scope_notice=rules.scope_notice,
        historical_evidence=template.historical_evidence,
        generated_by=f"language model {language_model.name}",
    )


# The deterministic template

def _template_explanation(
    plan: InvestmentRecommendationsAndWeights, rules: ExplanationRules
) -> InvestmentPlanExplanation:
    return InvestmentPlanExplanation(
        plan_id=plan.plan_id,
        rules_version=rules.version,
        summary=_summary(plan),
        allocation_rationale=[
            f"Your answers gave a risk score of {plan.risk_score} out of 100, which places you in the "
            f"{plan.risk_category} category.",
            *(_describe_driver(driver) for driver in plan.risk_drivers),
            *_describe_adjustments(plan),
            *(_describe_asset_class(asset_class, share, plan) for asset_class, share in plan.target_allocation.items()),
            *_describe_planning_inputs(plan.profile_basis),
        ],
        material_risks=_describe_risks(plan.identified_risks, rules),
        data_limitations=list(plan.data_limitations),
        scope_notice=rules.scope_notice,
        historical_evidence=_historical_evidence(plan),
    )


def _summary(plan: InvestmentRecommendationsAndWeights) -> str:
    basis = plan.profile_basis
    purpose = ""
    if basis.get("goal_label") and basis.get("horizon_years"):
        purpose = f" for {basis['goal_label'].lower()} in {years(basis['horizon_years'])}"
    return f"This simulated {plan.risk_category} plan{purpose} puts {_describe_allocation(plan.target_allocation)}."


def share_text(share: float) -> str:
    """A share as a percentage, with one decimal only when a whole number would misstate it."""
    return f"{share:.0%}" if abs(share * 100 - round(share * 100)) < 0.05 else f"{share:.1%}"


def _describe_allocation(target_allocation: dict[str, float]) -> str:
    parts = [f"{share_text(share)} in {asset_class}" for asset_class, share in target_allocation.items()]
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def _describe_driver(driver: dict) -> str:
    return f"Your answer about {driver['label']} (“{driver['answer']}”) {driver['effect']}."


def _describe_adjustments(plan: InvestmentRecommendationsAndWeights) -> list[str]:
    if plan.allocation_adjustments:
        return list(plan.allocation_adjustments)
    if plan.profile_basis:
        return [
            f"The starting mix for the {plan.risk_category} category needed no change for your horizon, "
            "your chance of needing the money early, or your loss limit."
        ]
    return []


def _describe_asset_class(asset_class: str, share: float, plan: InvestmentRecommendationsAndWeights) -> str:
    holdings = ", ".join(
        f"{r.symbol} {share_text(r.weight)}" + (f" ({r.name})" if r.name else "")
        for r in plan.recommendations
        if r.asset_class == asset_class
    )
    return f"{asset_class} {share_text(share)}: {holdings}."


def _describe_planning_inputs(basis: dict) -> list[str]:
    if not basis:
        return []
    cash, held = basis["investable_savings"], basis["current_holdings_value"]
    if basis["current_holdings"]:
        listing = ", ".join(f"{h['symbol']} {usd(h['value'])}" for h in basis["current_holdings"])
        lines = [f"The plan covers {usd(cash + held)}: {usd(cash)} of cash plus your current holdings ({listing})."]
    else:
        lines = [f"The plan covers the {usd(cash)} of cash you entered; you listed no current holdings."]
    if basis.get("monthly_contribution"):
        lines.append(
            f"Your {usd(basis['monthly_contribution'])} monthly contribution is recorded with the plan; "
            "the amounts shown cover what you have today."
        )
    lines.append("Saving this plan does not change your simulated cash or holdings.")
    return lines


def _describe_risks(identified_risks: list[str], rules: ExplanationRules) -> list[str]:
    if not identified_risks:
        raise ValueError("CS6.1.4.1 needs at least one identified risk for every plan")
    unworded = [risk for risk in identified_risks if risk not in rules.risk_language]
    if unworded:
        raise ValueError(f"Explanation Rules {rules.version} have no novice wording for: {', '.join(unworded)}")
    return [rules.risk_language[risk] for risk in identified_risks]


def _historical_evidence(plan: InvestmentRecommendationsAndWeights) -> list[str]:
    metrics = plan.plan_metrics
    if metrics is None:
        return ["No historical evidence is available for this mix."]
    snapshot = f" in price snapshot {plan.data_snapshot_id}" if plan.data_snapshot_id else ""
    direction = "gained" if metrics.annualized_return >= 0 else "lost"
    lines = [
        f"From {metrics.start} to {metrics.end} ({metrics.observations:,} trading days{snapshot}), this mix "
        f"{direction} {abs(metrics.annualized_return):.1%} a year on average, and its yearly volatility "
        f"(how much its value typically moved) was {metrics.annualized_volatility:.1%}."
    ]
    worst = metrics.worst_one_year_return
    if worst is None:
        lines.append("The sample is shorter than one year, so no one-year result is shown.")
    else:
        result = f"a {abs(worst):.1%} loss" if worst < 0 else f"still a {worst:.1%} gain"
        limit = ""
        if plan.max_one_year_loss is not None:
            limit = f"; you said you could accept a one-year loss of up to {plan.max_one_year_loss:.0%}"
            if worst < -plan.max_one_year_loss:
                limit += ", so this plan went beyond your limit in that period"
        lines.append(f"Its worst one-year result in that period was {result}{limit}.")
    lines.append("These figures describe the historical sample only and do not predict future results.")
    return lines


def _check_wording(explanation: InvestmentPlanExplanation, rules: ExplanationRules) -> None:
    texts = [
        explanation.summary,
        *explanation.allocation_rationale,
        *explanation.material_risks,
        *explanation.data_limitations,
        *explanation.historical_evidence,
    ]
    for text in texts:
        phrase = rules.first_prohibited_phrase(text)
        if phrase:
            raise ValueError(f"explanation breaks Explanation Rules {rules.version}: '{phrase}'")


# The language-model path

def contract_input(
    plan: InvestmentRecommendationsAndWeights, rules: ExplanationRules, template: InvestmentPlanExplanation
) -> dict:
    """The facts given to the model: the SPEC input schema, plus the evidence the template explains."""
    basis = plan.profile_basis
    return {
        "risk_score": plan.risk_score,
        "risk_level": plan.risk_category,
        "planning_inputs": {
            "goal": basis.get("goal_label", ""),
            "investment_horizon": years(basis["horizon_years"]) if "horizon_years" in basis else "",
            "financial_capacity": _financial_capacity(basis),
            "liquidity_needs": basis.get("liquidity_label", ""),
            "experience": basis.get("experience", ""),
        },
        "target_allocation": [{"asset_class": c, "weight": w} for c, w in plan.target_allocation.items()],
        "candidate_securities": [
            {"symbol": r.symbol, "name": r.name, "asset_class": r.asset_class, "weight": r.weight, "risk_metrics": {}}
            for r in plan.recommendations
        ],
        "identified_risks": list(plan.identified_risks),
        "data_limitations": list(plan.data_limitations),
        "risk_drivers": plan.risk_drivers,
        "allocation_adjustments": list(plan.allocation_adjustments),
        "approved_risk_wording": {risk: rules.risk_language[risk] for risk in plan.identified_risks},
        "historical_evidence": template.historical_evidence,
        "scope_notice": rules.scope_notice,
    }


def response_problem(response, approved: dict) -> str | None:
    """Validate model output against the exact text generated for this plan."""
    if not isinstance(response, dict) or set(response) != set(RESPONSE_FIELDS):
        return "it does not match the approved response fields"
    if response["summary"] not in approved["summary"]:
        return "its summary is outside the approved plan text"
    if response["scope_notice"] != approved["scope_notice"]:
        return "its scope notice differs from the approved notice"
    if response["data_limitations"] != approved["data_limitations"]:
        return "its limitations differ from those of the approved plan"
    for field in ("allocation_rationale", "material_risks"):
        items = response[field]
        if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
            return f"its {field} is not a list of sentences"
        if sorted(items) != sorted(approved[field]):
            return f"its {field} differs from the approved plan text"
    return None


SYSTEM_PROMPT = (
    "Write one JSON object by using approved_output from the user message. "
    "For summary, copy one of the supplied summary strings. For allocation_rationale "
    "and material_risks, copy every string exactly once. Put the most important "
    "item first in each list. Copy data_limitations and scope_notice exactly. "
    "Use exactly those five field names. Do not add text, change any string, or omit any item."
)


def _financial_capacity(basis: dict) -> str:
    if not basis:
        return ""
    return (
        f"{usd(basis['investable_savings'])} of cash to invest, {usd(basis['current_holdings_value'])} in current "
        f"holdings, {usd(basis['monthly_contribution'])} monthly contribution, "
        f"{usd(basis['annual_income'])} annual income"
    )


def years(count: int) -> str:
    return "1 year" if count == 1 else f"{count} years"


def usd(amount: float) -> str:
    return f"${amount:,.0f}"
