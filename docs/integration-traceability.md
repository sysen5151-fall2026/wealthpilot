# WealthPilot implementation traceability

This is the canonical Need → Requirement → Function or asset → Module → Evidence matrix. Requirement identifiers come from SPEC.md, the Innoslate function transcription, and the F.6 component allocations. Needs are grouped on this implementation side. A group does not by itself mean every relationship was confirmed in the cloud model. The [model flow inventory](traceability.md), [allocation rationale](requirements-flowdown.md), and [route mapping](route-table.md) refer back to this matrix.

| Need | Requirement IDs | Model function or asset | Code | Verification and status |
| --- | --- | --- | --- | --- |
| N-01 | SR-01, 1.1.2, 1.1.4, 1.1.11, 1.1.14, 1.2.4, 1.4.1 | F.1 / C.1 | investor_interface/, frontend/ | test_1_4_1_*, test_SR_01_*. Independent human review remains open. |
| N-01 | SR-01, 1.1.12, 1.2.5, 1.4.2 | F.2 / C.2 | risk_engine/ | test_1_4_2_* and UC.1 risk-score API tests. |
| N-01, N-05 | SR-01, 1.1.1, 1.1.6, 1.1.10, 1.2.2, 1.4.3 | F.3 / C.3 | allocation_engine/, historical_analysis/, model_flows/ | test_1_4_3_* and the nominal UC.1 cases. |
| N-01, N-05, N-07 | SR-14, 1.1.7, 1.1.13, 1.4.4 | F.4 / C.4, ENV.1 | screening_engine/, market_regulatory_environment/ | test_1_4_4_*, including leveraged products excluded. |
| N-01 | SR-01, 1.1.9, 1.4.5 | F.5 / C.5 | portfolio_construction_engine/ | test_1_4_5_* and UC.1 allocation checks. |
| N-02, N-03, N-07 | 1.1.8, 1.2.7, 1.4.6, 1.4.7, 1.4.8, CS6.2.3, CS6.2.4 | F.6 / C.6 | investment_plan_management/ | test_CS6_2_3_* verifies plan identity and content. test_CS6_2_4_* verifies educational controls. |
| N-02 | SR-02, SR-03, 1.4.6, CS6.1.1.1, CS6.1.1.2, CS6.1.2.1, CS6.1.4.1 | F.6.1 / C.6.1, IF.6.1, RA-01 | explanation_engine.py, language_model.py | test_CS6_1_4_1_*, test_CS6_1_1_1_*, test_CS6_1_2_1_*, and RA-01 fallback tests. Live Chrome verification. D13-01. |
| N-02, N-07 | SR-02, SR-13, CS6.1.1.2, CS6.1.2.2, CS6.1.4.2 | F.6.2 / C.6.2, IF.6.1, IF.6.2 | plan_presentation.py, frontend/ | test_CS6_1_4_2_*, test_CS6_1_1_2_*, test_SR_13_*. |
| N-03 | SR-04, 1.4.7, CS6.1.1.3, CS6.1.4.3 | F.6.3 / C.6.3, IF.6.2, IF.6.3 | save_authorization.py, api.py | test_CS6_1_4_3_*, test_CS6_1_1_3_*, test_SR_04_*. |
| N-03 | SR-05, 1.4.7, 1.4.8, CS6.1.1.3, CS6.1.4.4 | F.6.4 / C.6.4, IF.6.3, IF.6.4 | plan_repository.py, storage.py | test_CS6_1_4_4_*, including explicit SQLite read-back and state preservation. D13-04. |
| N-03 | 1.2.7, CS6.1.1.3, CS6.1.2.3, CS6.1.2.4, CS6.1.4.5 | F.6.5 / C.6.5, IF.6.4 | save_confirmation.py | test_CS6_1_4_5_* and successful-save UI and API checks. |
| N-05 | SR-09, SR-10, 1.1.5 | X.2 → F.3 / F.4 | market_data_provider/, fetch_price_snapshot.py, seed_demo_prices.py | test_N05_suitable_historical_data, test_fetch_snapshot.py, test_SR_10_*. D13-02. |
| N-07, N-08 | SR-13, SR-14, SR-15, NFR-04 | X.1, C.0, F.4, F.6.2 | frontend/, api.py, console.py | test_SR_13_*, test_SR_14_*, test_N08_*. Independent novice completion remains open. See allocation rationale for NFR-04 linkage status. |
| N-01, N-03, N-08 | SR-01, SR-04, SR-05, SR-15 | UC.1 / C.0, F.1–F.6 | app.py, pipeline.py, api.py, storage.py | test_api.py, verify_integration.py, live browser and saved-plan evidence. D13-03, D13-05. |
| N-03, N-04 | SR-06, SR-07, SR-08 | Secondary change approval and what-if prototypes, cloud allocation open | exploration.py, storage.py, api.py | test_SR_06_*, test_SR_07_SR_08_*, test_N04_* and test_exploration.py. |
| N-06 | SR-11, SR-12 | X.3 / C.0 administrative prototype, cloud allocation open | system_administration/, config/, baseline_recovery.py | test_configuration_*, test_N06_*, test_SR_12_*. Scripted operators and controlled recovery. |
| N-02, N-08 | NFR-01, CS6.2.1, CS6.2.2, CS6.1.3.1, CS6.1.3.2, CS6.1.3.3 | C.6, IF.6.1–IF.6.4, C.0 REST | language_model.py, frontend/, contracts/api-v1.yaml | Model benchmark and browser timing compared to 2 s and 10 s. Full qualification, comprehension, and conduit review remain open. |

Paths ending in .py often name files within the listed function's package. Named test prefixes refer to tests/test_uc1_functions.py, tests/test_functional_requirements.py, tests/test_explanation_language_model.py, tests/test_api.py, tests/test_exploration.py and tests/test_spec_acceptance.py. C.6 conduit and human acceptance gaps use their explicit verification scope in the final column.
