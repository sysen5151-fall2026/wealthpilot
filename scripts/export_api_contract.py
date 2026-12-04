"""Export the implemented HTTP API and callable F.6 ICOM contracts.

Run from the repository root: python scripts/export_api_contract.py
The x-model-operations are in-process Python calls, not new HTTP routes.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import yaml
from pydantic import TypeAdapter

from investment_plan_management import io_types
from investment_plan_management.explanation_engine import RESPONSE_SCHEMA
from wealthpilot_service.api import create_app


def ref(name):
    return {"$ref": f"#/components/schemas/{name}"}


def add_http_contract(contract, schemas):
    """Document runtime response branches that FastAPI cannot infer from dict returns."""
    text = {"type": "string"}
    strings = {"type": "array", "items": text}
    obj = {"type": "object"}
    fraction = {"type": "number", "minimum": 0, "maximum": 1}
    risk = {
        "type": "object",
        "required": ["risk_score", "risk_category", "max_one_year_loss", "strongest_factors",
                     "factors", "categories", "rules_version"],
        "properties": {
            "risk_score": {"type": "integer", "minimum": 0, "maximum": 100},
            "risk_category": text, "max_one_year_loss": fraction, "rules_version": text,
            "strongest_factors": {"type": "array", "items": obj},
            "factors": {"type": "array", "items": obj},
            "categories": {"type": "array", "items": obj},
        },
    }

    def shape(**properties):
        return {"type": "object", "required": list(properties), "properties": properties}

    def response(description, schema):
        return {"description": description, "content": {"application/json": {"schema": schema}}}

    schemas["ErrorDetail"] = shape(detail=text)
    schemas["InvestorInputErrors"] = shape(errors=strings)
    routes = contract["paths"]
    session = "/api/sessions/{session_id}"
    routes["/api/status"]["get"]["responses"]["200"] = response("System readiness", shape(
        scope_notice=text, configuration_id=text, rules_status=text, market_data=obj,
        explanation=shape(mode={"enum": ["template", "language model"]}, model={"type": ["string", "null"]}),
        learner_actions=strings,
    ))
    routes["/api/sessions"]["post"]["responses"]["200"] = response("Opened planning session", shape(
        session_id=text, scope_notice=text, requests_for_investor_input=obj,
    ))
    routes[session + "/investor-information"]["post"]["responses"]["200"] = response(
        "Interpreted profile and assessed risk", shape(scope_notice=text, risk_assessment=risk)
    )
    routes[session + "/plan"]["post"]["responses"]["200"] = response("Presented or withheld", {
        "oneOf": [
            shape(status={"const": "presented"}, scope_notice=text,
                  presented_plan=ref("PresentedInvestmentPlan"),
                  screening=shape(candidates=strings, exclusions={"type": "array", "items": obj})),
            shape(status={"const": "withheld"}, scope_notice=text, reason=text, limitations=strings),
        ],
    })
    save = routes[session + "/plan-save-requests"]["post"]["responses"]
    save["200"] = response("Save outcome. Success requires matched write and read-back.", shape(
        status={"enum": ["saved", "not_authorized", "rejected", "failed"]}, detail=text, scope_notice=text,
        saved_plan={"anyOf": [ref("SavedInvestmentPlan"), {"type": "null"}]},
        confirmation={"anyOf": [ref("SavedPlanConfirmation"), {"type": "null"}]},
        simulated_portfolio_before={"type": ["object", "null"]},
        simulated_portfolio_after={"type": ["object", "null"]},
    ))
    routes["/api/saved-plans"]["get"]["responses"]["200"] = response(
        "Saved plan records", shape(scope_notice=text, saved_plans={"type": "array", "items": shape(
            plan_id=text, saved_at=text, risk_category={"type": ["string", "null"]},
            risk_score={"type": ["integer", "null"]}, target_allocation=obj,
        )})
    )
    routes["/api/saved-plans/{plan_id}"]["get"]["responses"]["200"] = response(
        "Saved plan read-back", shape(scope_notice=text, saved_plan=ref("ReviewedPlanSnapshot"))
    )
    for path, operations in routes.items():
        if "{session_id}" in path or "{plan_id}" in path:
            for operation in operations.values():
                operation["responses"]["404"] = response("Session or saved plan ID is unknown", ref("ErrorDetail"))
    for route in ("/plan", "/plan-save-requests"):
        routes[session + route]["post"]["responses"]["409"] = response(
            "Required preceding use-case step or confirmation is missing", ref("ErrorDetail")
        )
    routes[session + "/investor-information"]["post"]["responses"]["422"] = response(
        "Malformed request or invalid investor fields",
        {"anyOf": [ref("InvestorInputErrors"), ref("HTTPValidationError")]},
    )


def build_contract():
    contract = create_app().openapi()
    contract["info"]["description"] = (
        "WealthPilot UC.1 educational simulator. paths are implemented HTTP routes. "
        "x-model-operations specify local Python calls on the F.6 second-level IDEF0; "
        "they do not create network endpoints. Types describe serialized dataclass values. "
        "Cross-field authorization, plan identity and content equality are enforced by code and tests."
    )
    contract["servers"] = [{"url": "http://127.0.0.1:8000"}]
    schemas = contract.setdefault("components", {}).setdefault("schemas", {})
    names = ["InvestmentRecommendationsAndWeights", "ExplanationRules", "InvestmentPlanExplanation",
             "PresentedInvestmentPlan", "ReviewedPlanSnapshot", "PlanSaveRequest",
             "AuthorizedPlanSavePayload", "PlanPersistenceResult", "SavedInvestmentPlan", "SavedPlanConfirmation"]
    for name in names:
        schema = TypeAdapter(getattr(io_types, name)).json_schema(ref_template="#/components/schemas/{model}")
        schemas.update(schema.pop("$defs", {}))
        schemas[name] = schema

    schemas["PresentedInvestmentPlan"]["properties"]["content"] = ref("ReviewedPlanSnapshot")
    schemas["SavedInvestmentPlan"]["properties"]["content"] = ref("ReviewedPlanSnapshot")
    add_http_contract(contract, schemas)
    contract["x-language-model-boundary"] = {
        "client": "C.6.1 via investment_plan_management/language_model.py",
        "endpoint": "POST /v1/chat/completions on a configured loopback server",
        "input": "Authoritative plan facts and approved_output strings from SPEC.md",
        "output": RESPONSE_SCHEMA,
        "selection": "All fields are zero-based indices into approved_output. F.6.1 retains every required sentence.",
        "units": "Allocation and holding weights are fractions from 0 to 1; prose shows percent. Risk score is points from 0 to 100.",
        "timeout": "30 seconds by default, configured per request by WEALTHPILOT_LLM_TIMEOUT.",
        "failure": "Unavailable, malformed and unapproved results use the deterministic explanation. The adapter retries HTTP 400 once without response_format and never follows redirects.",
        "validation": "The adapter parses the envelope and JSON object. F.6.1 rejects unknown fields and out-of-range selections and resolves trusted text locally. F.6.2 presents the selected explanation with the authoritative plan.",
        "modelView": "C.6 I-Squared, IF.6.1, and Integration Action INT.1",
    }
    contract["x-units"] = {
        "weights, target_allocation, max_one_year_loss": "unitless fraction from 0 to 1",
        "risk_score": "points, 0 to 100",
        "plan_metrics.annualized_return, annualized_volatility, worst_one_year_return": "unitless ratio",
        "adjusted_close": "USD per share for the configured US-listed instruments",
        "income, savings, holding values and simulated amount fields": "USD",
        "monthly_contribution": "USD per month",
        "horizon_years": "years",
        "market dates": "ISO 8601 YYYY-MM-DD",
    }

    definitions = [
        ("F.6.1", "C.6.1", "investment_plan_management.explanation_engine.explain_investment_plan",
         {"recommendations_and_weights": "InvestmentRecommendationsAndWeights"},
         {"explanation_rules": "ExplanationRules"}, {"investment_plan_explanation": "InvestmentPlanExplanation"},
         ["CS6.1.4.1", "CS6.1.2.1"], ["IF.6.1"],
         "Optional language_model is a mechanism adapter; invalid/unavailable replies fall back to the approved template. ValueError rejects unsupported risk wording or invalid explanation content."),
        ("F.6.2", "C.6.2", "investment_plan_management.plan_presentation.present_investment_plan",
         {"recommendations_and_weights": "InvestmentRecommendationsAndWeights", "investment_plan_explanation": "InvestmentPlanExplanation"},
         {"explanation_rules": "ExplanationRules"}, {"presented_investment_plan": "PresentedInvestmentPlan", "reviewed_plan_snapshot": "ReviewedPlanSnapshot"},
         ["CS6.1.4.2", "CS6.1.1.2"], ["IF.6.1", "IF.6.2"],
         "Returns a tuple in output order. A different plan_id or rules version raises ValueError. The displayed content equals the reviewed snapshot."),
        ("F.6.3", "C.6.3", "investment_plan_management.save_authorization.validate_explicit_plan_save_request",
         {"reviewed_plan_snapshot": "ReviewedPlanSnapshot"}, {"plan_save_request": "PlanSaveRequest"},
         {"authorized_plan_save_payload": "AuthorizedPlanSavePayload"},
         ["CS6.1.4.3", "CS6.1.1.3"], ["IF.6.2", "IF.6.3"],
         "plan_save_request may be None. Missing request, action other than save, empty request_id or different plan_id returns None, without persistence."),
        ("F.6.4", "C.6.4", "investment_plan_management.plan_repository.persist_reviewed_investment_plan",
         {"authorized_plan_save_payload": "AuthorizedPlanSavePayload"}, {"plan_save_request": "PlanSaveRequest"},
         {"plan_persistence_result": "PlanPersistenceResult"},
         ["CS6.1.4.4", "1.4.7", "1.4.8"], ["IF.6.3", "IF.6.4"],
         "plan_store is the repository mechanism adapter (write/read). Status is succeeded only after exact read-back. Rejected authorization yields rejected; write/read-back errors yield failed. Neither is success."),
        ("F.6.5", "C.6.5", "investment_plan_management.save_confirmation.confirm_successful_plan_save",
         {"plan_persistence_result": "PlanPersistenceResult"}, {"plan_save_request": "PlanSaveRequest"},
         {"saved_investment_plan": "SavedInvestmentPlan", "saved_plan_confirmation": "SavedPlanConfirmation"},
         ["CS6.1.4.5", "1.2.7"], ["IF.6.4"],
         "Returns a tuple in output order only for succeeded, non-null content with matching plan_id and request_id. Otherwise returns None, without a successful-save confirmation."),
    ]
    contract["x-model-operations"] = []
    for fid, asset, callable_name, inputs, controls, outputs, requirements, interfaces, semantics in definitions:
        contract["x-model-operations"].append({
            "functionId": fid, "mechanismId": asset, "callable": callable_name,
            "transport": "in-process Python call", "inputs": {k: ref(v) for k, v in inputs.items()},
            "controls": {k: ref(v) for k, v in controls.items()}, "outputs": {k: ref(v) for k, v in outputs.items()},
            "requirementIds": requirements, "interfaceIds": interfaces, "semantics": semantics,
        })
    contract["x-model-flows"] = [
        {"id": "IO.6.1", "name": "Reviewed Plan Snapshot", "from": "F.6.2", "to": "F.6.3", "interfaceId": "IF.6.2", "schema": ref("ReviewedPlanSnapshot")},
        {"id": "IO.6.2", "name": "Authorized Plan Save Payload", "from": "F.6.3", "to": "F.6.4", "interfaceId": "IF.6.3", "schema": ref("AuthorizedPlanSavePayload")},
        {"id": "IO.6.3", "name": "Plan Persistence Result", "from": "F.6.4", "to": "F.6.5", "interfaceId": "IF.6.4", "schema": ref("PlanPersistenceResult")},
        {"id": "Investment Plan Explanation", "from": "F.6.1", "to": "F.6.2", "interfaceId": "IF.6.1", "schema": ref("InvestmentPlanExplanation")},
    ]
    return contract


if __name__ == "__main__":
    target = ROOT / "contracts" / "api-v1.yaml"
    target.parent.mkdir(exist_ok=True)
    target.write_text(yaml.safe_dump(build_contract(), sort_keys=False, allow_unicode=True))
    print(f"Exported {target.relative_to(ROOT)}")
