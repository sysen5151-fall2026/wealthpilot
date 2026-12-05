"""Record actual model selection fields and UC.1 outcomes for five synthetic cases."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from verify_integration import ROOT, SAMPLE_INVESTOR, exercise
from wealthpilot_service import Planner
from wealthpilot_service.api import create_app
from investment_plan_management import LanguageModelError, language_model_from_environment
from investment_plan_management.explanation_engine import SELECTION_FIELDS


class RecordedModel:
    """Keep only the three numeric fields in this verification process."""
    def __init__(self, backend):
        self.backend = backend
        self.name = backend.name
        self.observed = []

    def complete_json(self, system, user, schema):
        try:
            reply = self.backend.complete_json(system, user, schema)
        except LanguageModelError:
            self.observed.append(None)
            raise
        self.observed.append({field: reply[field] for field in SELECTION_FIELDS
                              if type(reply.get(field)) is int})
        return reply


def run(snapshot):
    backend = language_model_from_environment()
    if backend is None:
        raise SystemExit("Configure the local model before running this audit.")
    model = RecordedModel(backend)
    cases = [
        ("conservative", 5, "high", "sell_all", "none", "loss_5", "preserve", "unstable"),
        ("cautious", 10, "medium", "sell_some", "a_little", "loss_10", "income", "somewhat_unstable"),
        ("baseline", 25, "low", "hold", "a_little", "loss_20", "balanced", "somewhat_stable"),
        ("growth", 30, "low", "buy_more", "a_lot", "loss_30", "growth", "stable"),
        ("short-horizon", 8, "high", "hold", "some", "loss_20", "balanced", "stable"),
    ]
    profiles = {}
    for name, horizon, liquidity, *answers in cases:
        investor = deepcopy(SAMPLE_INVESTOR)
        investor["financial_profile"].update(horizon_years=horizon, liquidity_needs=liquidity)
        investor["risk_questionnaire_responses"].update(
            zip(investor["risk_questionnaire_responses"], answers, strict=True)
        )
        profiles[name] = investor

    with TemporaryDirectory() as directory:
        planner = Planner(snapshot_directory=snapshot, database_path=Path(directory) / "audit.db", language_model=model)
        with TestClient(create_app(planner)) as client:
            for investor in profiles.values():
                exercise(client, investor)
            rows = []
            for _ in range(6):
                for name, investor in profiles.items():
                    model.observed.clear()
                    row = exercise(client, investor)
                    assert len(model.observed) == 1
                    rows.append({"trial": len(rows) + 1, "profile": name,
                                 "indices": model.observed[0], **row})
    selections = Counter(tuple(row["indices"].get(field) for field in SELECTION_FIELDS)
                         for row in rows if row["indices"] is not None)
    return {
        "scope": "Application TestClient ASGI, with actual model round trip over loopback. "
                 "Warm-up ran once per profile before six measured passes. Normal prompt cache enabled. "
                 "Report distinct plan and selection counts as observations only.",
        "model": backend.name,
        "profile_count": len(profiles),
        "trial_count": len(rows),
        "distinct_allocations": len({tuple(row["allocation"].items()) for row in rows}),
        "model_adopted": sum(row["explanation_source"].startswith("language model ") for row in rows),
        "profiles": profiles,
        "selection_counts": [
            {"indices": dict(zip(SELECTION_FIELDS, values, strict=True)), "count": count}
            for values, count in selections.items()
        ],
        "observations": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=ROOT / "data" / "demo-prices")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.snapshot), indent=2) + "\n")
