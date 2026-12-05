# Traceability: model functions to code

The [Chapter 13 implementation matrix](integration-traceability.md) is the canonical mapping of need, requirement, function or asset, code and evidence. This file preserves the Innoslate flow transcription and payload names used to interpret that matrix.

## Flows on the first-level IDEF0 of F.0

| Flow | From | To | Type in code |
| --- | --- | --- | --- |
| Requests for Investor Input | F.1 | X.1 | `dict` from `requests_for_investor_input` |
| Financial Profile, Risk Questionnaire Responses, Current Holdings | X.1 | F.1 | request body of `POST /api/sessions/{id}/investor-information` |
| Investor Profile and Risk Questionnaire Responses | F.1 | F.2 | `model_flows.InvestorProfileAndResponses` |
| Risk Score and Risk Category | F.2 | F.3, X.1 | `model_flows.RiskScoreAndCategory` |
| Profile Interpretation Confirmation (control) | X.1 | F.3 | `profile_interpretation_confirmed` |
| Market Data Request | F.3 | X.2 | `model_flows.MarketDataRequest` |
| Historical Market Data | X.2 | F.3, F.4 | `model_flows.HistoricalMarketData` |
| Target Asset Allocation | F.3 | F.4, F.5 | `model_flows.TargetAssetAllocation` |
| Screened Candidate Securities | F.4 | F.5 | `model_flows.ScreenedCandidateSecurities` |
| Investment Recommendations and Weights | F.5 | F.6 | `model_flows.InvestmentRecommendationsAndWeights` |
| Controls from X.3 and ENV.1 | X.3, ENV.1 | F.1 to F.6 | sections of `config/rules.json`, loaded by `system_administration.load_configuration` |

## Flows between the F.6 functions

| Flow | From | To | Type in code |
| --- | --- | --- | --- |
| Investment Recommendations and Weights | F.5 | F.6.1, F.6.2 | `InvestmentRecommendationsAndWeights` |
| Explanation Rules (control) | X.3 | F.6.1, F.6.2 | `ExplanationRules` |
| Investment Plan Explanation | F.6.1 | F.6.2, X.1 | `InvestmentPlanExplanation` |
| Presented Investment Plan | F.6.2 | X.1 | `PresentedInvestmentPlan` |
| IO.6.1 Reviewed Plan Snapshot | F.6.2 | F.6.3 | `ReviewedPlanSnapshot` |
| Plan Save Request (control) | X.1 | F.6.3, F.6.4, F.6.5 | `PlanSaveRequest` |
| IO.6.2 Authorized Plan Save Payload | F.6.3 | F.6.4 | `AuthorizedPlanSavePayload` |
| IO.6.3 Plan Persistence Result | F.6.4 | F.6.5 | `PlanPersistenceResult` |
| Saved Investment Plan | F.6.5 | X.1 | `SavedInvestmentPlan` |
| Saved Plan Confirmation | F.6.5 | X.1 | `SavedPlanConfirmation` |

The F.6 types are defined in `investment_plan_management/io_types.py`; Investment Recommendations and Weights comes from `model_flows/`.

## Milestone 2 navigation and verification scope

The existing C.6 tests have moved to `tests/test_functional_requirements.py`, retaining their requirement names and assertions. `tests/test_model_contract.py` additionally checks recorded signatures, generated schemas, real serialized payloads and internal flow continuity. See `docs/route-table.md` for product entry points, `contracts/api-v1.yaml` for implemented operations, the [canonical matrix](integration-traceability.md) for requirement coverage, and `docs/requirements-flowdown.md` for allocation rationale. A local successful run does not establish a successful GitHub Actions run or completed stakeholder acceptance.

## Prototype scope

The implementation-side prototype mappings for what-if, simulated change approval, and recovery appear in the [canonical matrix](integration-traceability.md). Their cloud allocation remains open.
