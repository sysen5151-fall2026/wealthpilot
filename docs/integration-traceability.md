# Chapter 13 implementation traceability

This implementation-side matrix consolidates SPEC.md, the older flowdown and traceability records, the integration model and the tests. The listed tests demonstrate software behavior within their stated environment. Secondary coursework prototypes retain open cloud allocation as documented below.

| Need | Implemented requirement | Innoslate function and asset | Module | Verification and status |
| --- | --- | --- | --- | --- |
| N-01 | SR-01, 1.4.1, 1.4.2 | F.1/C.1, F.2/C.2 | investor_interface, risk_engine | test_1_4_1_*, test_1_4_2_*, test_SR_01_*. Independent human review open. |
| N-01 | SR-01, 1.4.3–1.4.5 | F.3/C.3, F.4/C.4, F.5/C.5 | allocation_engine, screening_engine, portfolio_construction_engine, historical_analysis, model_flows | test_1_4_3_*, test_1_4_4_*, test_1_4_5_* and 30 Chapter 13 nominal API runs. |
| N-02 | SR-02, SR-03, 1.4.6, CS6.1.4.1, CS6.1.2.1 | F.6.1/C.6.1, IF.6.1, RA-01 | investment_plan_management/explanation_engine.py, language_model.py | test_CS6_1_4_1_*, test_RA_01_reversal_wording_uses_fallback. D13-01. Live model adopted in Chrome on December 4. Learner comprehension open. |
| N-02, N-07 | SR-02, SR-13, CS6.1.4.2, CS6.1.1.2 | F.6.2/C.6.2, IF.6.1 and IF.6.2 | plan_presentation.py, frontend | test_CS6_1_4_2_*, test_CS6_1_1_2_*, test_SR_13_*. |
| N-03 | SR-04, 1.4.7, CS6.1.4.3, CS6.1.1.3 | F.6.3/C.6.3, IF.6.2 and IF.6.3 | save_authorization.py, wealthpilot_service/api.py | test_CS6_1_4_3_*, test_SR_04_*. |
| N-03 | SR-05, 1.4.8, CS6.1.4.4, CS6.1.4.5, 1.2.7 | F.6.4/C.6.4, F.6.5/C.6.5, IF.6.4 | plan_repository.py, save_confirmation.py, wealthpilot_service/storage.py | test_CS6_1_4_4_*, test_CS6_1_4_5_*, 42 controlled matching read-backs plus the live API and browser runs. SQLite realization D13-04. |
| N-03 | SR-06 | Secondary change approval, cloud allocation open | wealthpilot_service/exploration.py, storage.py | test_SR_06_save_is_not_separate_change_approval. Isolated simulated ledger. |
| N-04 | SR-07, SR-08 | Secondary what-if flow, cloud allocation open | wealthpilot_service/exploration.py, api.py | test_SR_07_SR_08_*, test_N04_goal_based_exploration. Local contribution comparison prototype. |
| N-05 | SR-09, SR-10, 1.4.3, 1.4.4 | X.2 to F.3/F.4 | market_data_provider, scripts/fetch_price_snapshot.py, scripts/seed_demo_prices.py | test_N05_suitable_historical_data, test_fetch_snapshot.py and test_SR_10_*. D13-02. |
| N-06 | SR-11, SR-12 | X.3 / C.0 operation, model allocation for recovery open | system_administration, config, scripts/baseline_recovery.py | test_N06_reproducible_operation and test_SR_12_changed_frozen_baseline_is_not_restored. Scripted operators. |
| N-07 | SR-13, SR-14, CS6.2.4 | C.0, F.4, F.6.2, X.1 and ENV.1 | frontend, wealthpilot_service/api.py, market_regulatory_environment | test_CS6_2_4_*, test_SR_13_*, test_SR_14_*, test_1_4_4_leveraged_products_are_excluded. |
| N-08, N-01 | SR-15, SR-01 | UC.1, X.1, C.0 and F.1–F.6 | app.py, investor_interface/console.py, frontend, wealthpilot_service/pipeline.py, api.py | test_N08_usable_educational_exercise, test_api.py, scripts/verify_integration.py. Live browser/model demonstration recorded. Human unassisted completion remains open. |
| N-02, N-08 | CS6.2.1, CS6.2.2, CS6.1.3.1–CS6.1.3.3 | C.6/IF.6.1–IF.6.4 | investment_plan_management, frontend, contracts/api-v1.yaml | Component timing spike, conduit inspection planned. Browser timing target and human comprehension remain open. |
