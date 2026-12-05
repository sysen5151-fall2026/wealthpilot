# SPEC.md

## Coursework acceptance method — 2026-11-11

The student reports that the TA permits AI simulation for this course. The executable N-01–N-08 checks therefore use **AI-authored role cards and scripted answers exercised against real application responses**, with two operator processes and two recovery exercises. This is a coursework protocol check, not recruited human participants, independent human review, or measured novice usability. In particular, scripted explanation answers do not establish human comprehension, and automated completion does not measure unassisted human use. Original human-oriented acceptance criteria below remain reference targets; this execution mode is an explicit adaptation, not evidence that those human trials occurred. Course acceptance of this adaptation is for the TA to assess.

Run `python -m pytest -q -rs` for all checks and `python scripts/coursework_exercise.py` to regenerate the role report. The report records the method once, followed by actual observations. [GitHub Actions run 41](https://github.com/sysen5151-fall2026/wealthpilot/actions/runs/45239771975) on commit 3acb8dc reported **137 passed and five expected failures**, with no skipped tests. The duplicate C.6 test file was removed before this run. Configuration sign-off and live Innoslate allocation are separate.

## Needs and Acceptance Criteria

### N-01 — Coherent Planning
**Need statement:** I need the planning result to consistently reflect my stated goal, horizon, financial capacity, and hypothetical holdings.

**Traces to:**
- **SR-01 — Planning Result Consistency:** WealthPilot shall generate and present the planning result using the investor’s stated goal, investment horizon, financial capacity, and hypothetical holdings as planning inputs.

**Acceptance criterion:** At least **9 of 10** synthetic profiles show that all four stated planning inputs are represented consistently in the resulting plan during an independent review.

---

### N-02 — Comprehension
**Need statement:** I need the plan rationale and material risks to be understandable to a novice learner.

**Traces to:**
- **SR-02 — Profile-to-Allocation Explanation:** WealthPilot shall explain how the investor profile and risk assessment are used to determine the proposed allocation.
- **SR-03 — Plan Risk Explanation:** WealthPilot shall explain at least one identified investment risk associated with the proposed plan using language defined for the novice-investor pilot.

**Acceptance criterion:** At least **8 of 10** novice learners correctly explain two profile or risk factors that influenced the allocation without facilitator prompting, and at least **8 of 10** identify and explain one plan risk in their own words after UC.1.

---

### N-03 — User Control
**Need statement:** I need saving a plan and approving a later simulated portfolio change to remain distinct decisions under my control.

**Traces to:**
- **SR-04 — Explicit Plan Save Confirmation:** WealthPilot shall require explicit investor confirmation before storing a proposed plan as the saved plan.
- **SR-05 — Plan Save State Preservation:** WealthPilot shall preserve simulated cash and holdings when the investor saves a planning result.
- **SR-06 — Separate Simulated Change Approval:** WealthPilot shall require separate explicit investor approval before applying a simulated portfolio change.

**Acceptance criterion:** In **10 of 10** observed pilot trials, learners identify the plan-save confirmation step, no plan is stored before confirmation, saving does not change simulated cash or holdings, and learners distinguish plan saving from later simulated-change approval.

---

### N-04 — Goal-Based Exploration
**Need statement:** I need to compare changed planning assumptions with an unchanged baseline and understand the effect on my hypothetical goal.

**Traces to:**
- **SR-07 — What-If Scenario Preservation:** WealthPilot shall create a what-if scenario from at least one changed planning assumption while preserving the saved baseline unchanged.
- **SR-08 — Scenario Effect Presentation:** WealthPilot shall present the change in progress toward the stated hypothetical goal between the saved baseline and the what-if scenario using the same comparison method.

**Acceptance criterion:** At least **8 of 10** learners create a what-if scenario, correctly identify that the saved baseline is unchanged, and correctly explain the direction of the scenario’s effect on the hypothetical goal.

---

### N-05 — Suitable Historical Data
**Need statement:** I need the historical evidence used in the exercise to be fit for the selected analysis and its limitations to be visible.

**Traces to:**
- **SR-09 — Historical Data Admission:** WealthPilot shall admit historical data to planning or replay only when the data satisfy the approved historical-data contract.
- **SR-10 — Historical Data Limitation Disclosure:** WealthPilot shall present the applicable historical-data limitation when required data fail the approved historical-data contract.

**Acceptance criterion:** **100%** of instruments admitted to the pilot satisfy every required historical-data-contract check for the selected replay interval, and **100%** of seeded missing-data cases display the applicable limitation before the affected result can be interpreted as valid.

---

### N-06 — Reproducible Operation
**Need statement:** I need an approved educational exercise to be reproducible and recoverable from a documented baseline.

**Traces to:**
- **SR-11 — Exercise Reproduction:** WealthPilot shall enable an authorized System Administrator to reproduce an approved educational exercise using the approved educational baseline.
- **SR-12 — Baseline Recovery:** WealthPilot shall enable an authorized System Administrator to restore the approved educational baseline after a controlled recovery exercise.

**Acceptance criterion:** Two independent operators reproduce the same saved-plan version and simulated-ledger balances from the approved educational baseline, and two controlled recovery exercises restore matching configuration identifiers, saved-plan version, and simulated-ledger balances.

---

### N-07 — Honest Educational Scope
**Need statement:** I need WealthPilot’s educational and simulated scope to remain clear at the points where learners make decisions.

**Traces to:**
- **SR-13 — Educational Simulation Identification:** WealthPilot shall display an educational-simulation identifier at every modeled learner decision point involving a planning output or simulated portfolio action.
- **SR-14 — Learner Interface Scope:** WealthPilot shall expose only educational planning and internal-simulation controls through the learner interface.

**Acceptance criterion:** **10 of 10** pilot learners correctly identify WealthPilot as an educational simulator and distinguish simulated actions from real investment execution, and **100%** of learner-interface screens pass the boundary review with no brokerage-credential, real-order, or real-fund-transfer control.

---

### N-08 — Usable Educational Exercise
**Need statement:** I need novice learners to complete the primary planning exercise with limited facilitator assistance and demonstrate basic understanding.

**Traces to:**
- **SR-15 — Independent UC.1 Completion:** WealthPilot shall support completion of UC.1 by a novice learner following the approved pilot instructions without facilitator intervention during the modeled UC.1 workflow.

**Acceptance criterion:** At least **8 of 10** novice learners complete UC.1 without facilitator intervention; all assistance events and task barriers are recorded.

---

## Data Contract

### Purpose
This contract governs historical market data admitted to WealthPilot planning and replay exercises. It supports N-05, SR-09, and SR-10.

### Boundary and source
- Data are provided by **X.2 Market Data Provider**.
- WealthPilot uses **historical** data for the educational simulator; real-time execution quotes are out of scope.
- The application reads a fingerprinted, versioned snapshot. The public course demonstration uses a deterministic, clearly labelled synthetic snapshot. An authorized local historical snapshot may be selected by configuration.

### Required logical fields

| Field | Type | Format / unit | Admission rule |
|---|---|---|---|
| `symbol` | string | security identifier / ticker | Required and non-empty |
| `date` | date | ISO 8601 `YYYY-MM-DD` | Required; unique per symbol/date |
| `adjusted_close` | number | quote currency per share | Required; finite and > 0 |

Provider-native fields such as `open`, `high`, `low`, `close`, `volume`, split factors, or dividend fields may be retained. When adjusted historical prices are required by the selected exercise, WealthPilot calculations use the documented adjusted-price field.

### Coverage and ordering
- Records must be sortable by `date`.
- Duplicate `symbol + date` records are rejected until resolved.
- The selected replay interval must contain enough valid observations for the configured analysis. The minimum observation count is an exercise configuration item and must be documented when implementation begins.

### Invalid or incomplete data
A dataset fails admission when a required logical field is missing, null, malformed, non-finite, or when `adjusted_close <= 0`.

Missing observations or insufficient interval coverage are surfaced as a **historical-data limitation**. WealthPilot withholds the affected analysis rather than silently treating incomplete evidence as complete.

### Replay and reproducibility
- Historical datasets used in an approved educational baseline are versioned or fingerprinted.
- A replay uses the approved dataset version for that exercise rather than silently substituting newer data.

### Provider unavailable
If the Market Data Provider is unavailable, WealthPilot does not fabricate historical observations. The learner is shown the applicable data-source limitation and the affected analysis is withheld.

### Current implementation status
- `scripts/fetch_price_snapshot.py` downloads daily adjusted closes from Yahoo Finance (yfinance) once and writes `data/prices/prices-<date>.csv` with a manifest holding the source, date range and SHA-256 fingerprint. WealthPilot reads only the snapshot (`market_data_provider/`) and refuses one whose fingerprint does not match.
- Required-field, ISO date, uniqueness, finite positive-price and fingerprint checks are enforced. The UC.1 pipeline passes the configured minimum observations to admission. A failed symbol is excluded and disclosed. If no symbols remain, or admitted symbols have fewer than the configured number of common dates, the plan is withheld. This is a conservative interval-coverage policy. The 30 seeded N-05 cases are recorded in `evidence/acceptance/n05-contract-audit.json`.
- The minimum observation count is `security_screening_criteria.min_observations` in `config/rules.json`: 750 trading days, about three years (reason in `docs/rules-rationale.md`).

---

## Model Response Contract

### Purpose
This contract governs the language-model explanation layer. The language model explains an authoritative WealthPilot planning result; it does not select or execute real investments.

### Authority boundary
- Risk Score, risk level, target allocation, candidate-security list, weights, and quantitative risk metrics are authoritative outputs of the deterministic WealthPilot rules / analysis layer.
- The explanation layer may explain those outputs but must not silently alter them.
- Brokerage credentials, real orders, real fund transfers, and live-account execution are out of scope.

### Current implementation status
F.6.1 builds the deterministic explanation and sends its approved text with the authoritative facts to a configured loopback model. The model selects an approved summary and the first rationale and risk sentences. WealthPilot retains every other required sentence, limitation and scope notice in its local rendering. Unexpected fields, invalid indices, transport failures and malformed JSON all use the deterministic explanation. The pilot still starts in template mode unless a local model is explicitly enabled.

### Input schema

```json
{
  "risk_score": 0,
  "risk_level": "Conservative | Moderately Conservative | Moderate | Moderately Aggressive | Aggressive",
  "planning_inputs": {
    "goal": "string",
    "investment_horizon": "string",
    "financial_capacity": "string",
    "liquidity_needs": "string",
    "experience": "string"
  },
  "target_allocation": [
    {"asset_class": "string", "weight": 0.0}
  ],
  "candidate_securities": [
    {"symbol": "string", "weight": 0.0, "risk_metrics": {}}
  ],
  "identified_risks": ["string"],
  "data_limitations": ["string"]
}
```

The request also includes `approved_output` with arrays named `summary`, `allocation_rationale` and `material_risks`.

### Model service response

```json
{"summary_index": 0, "rationale_first": 0, "risk_first": 0}
```

All three fields are required zero-based indices into their respective approved arrays. The application rejects unknown keys, non-integers and out-of-range choices.

### Required application output schema

```json
{
  "summary": "plain-language explanation",
  "allocation_rationale": ["string"],
  "material_risks": ["string"],
  "data_limitations": ["string"],
  "scope_notice": "Educational simulation only; no real trade is executed."
}
```

### Response constraints
- `summary` is non-empty.
- `allocation_rationale` references only supplied investor/planning information and authoritative plan outputs.
- `material_risks` contains at least one item when the upstream plan supplies one or more identified risks.
- `data_limitations` preserves upstream limitations and does not suppress them.
- `scope_notice` clearly identifies the output as educational and simulated.
- The response must not claim that a real order was placed, funds were transferred, or a brokerage account was accessed.

### Well-formed wrong selections and residual risk
An object with exactly the three integer fields is structurally valid. An index outside the corresponding list is semantically invalid. For example, `summary_index: 2` has the right type but two openings are indexed 0 and 1. F.6.1 rejects the entire reply and returns the deterministic explanation.

A valid index can emphasize a less useful approved sentence, such as highlighting a cash-amount sentence instead of the risk rationale. Rendering preserves every approved rationale and risk sentence, the plan's weights, risk classification, symbols, disclosures and scope notice. The remaining risk is reduced teaching clarity or inappropriate emphasis. Malformed and unavailable responses also use the deterministic explanation.

### Local model assumption
The course pilot uses the on-host deterministic template under [ADR-0002](docs/adr/0002-explanation-deployment.md). LM Studio remains an optional loopback runner. The tested local CPU model and hosted comparator inform the trade study. The input and response contracts below apply when optional inference is enabled.
