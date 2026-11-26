"""Student-operated capstone experiment. Run only after publishing the AI-off prediction."""
import argparse
import json
import re
import subprocess

from ai_review import scenario_selection
from apple import valuation_cases
from apple_inputs import notebook_inputs
from committee import (DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP, REVIEW_DATE, ROOT,
                       VALUATION_DATE, escalation, prospective_report, reviewed_snapshot)
from recorded_review import load_recorded_review

PREDICTION_PATH = "docs/locked-prediction.md"
ASSUMPTION = "products_gross_margin"


def read_prediction(commit):
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Use the full Git SHA of your published prediction commit.")
    result = subprocess.run(
        ["git", "show", f"{commit}:{PREDICTION_PATH}"], cwd=ROOT,
        capture_output=True, text=True, check=False,
    )
    if result.returncode or not result.stdout.strip() or "[fill in]" in result.stdout:
        raise ValueError("The specified commit must contain the completed prediction file.")
    if subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=ROOT,
                      capture_output=True, check=False).returncode:
        raise ValueError("The prediction commit must be in this checkout's history.")


def run_case(inputs, history, holdings, required):
    cases = valuation_cases(inputs)
    reports = prospective_report({name: cases[name] for name in required},
                                 inputs.market_price, history, holdings, REVIEW_DATE)
    triggers = escalation(reports, DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP)
    return {"scenarios": reports, "triggers": triggers,
            "committee_outcome": "Escalate to committee review" if triggers else "Neither threshold met"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prediction-commit", required=True)
    parser.add_argument("--products-gross-margin-pct", type=float, required=True)
    args = parser.parse_args()
    try:
        read_prediction(args.prediction_commit)
        inputs = notebook_inputs()
        old = inputs.assumptions[ASSUMPTION]
        changed = args.products_gross_margin_pct / 100
        if not 0 < changed < 1 or changed == old:
            raise ValueError("Provide a distinct Products gross margin in percent units.")
        history = reviewed_snapshot("visible-output.json")
        holdings = reviewed_snapshot("holdings.json")
        required = scenario_selection(load_recorded_review(VALUATION_DATE))
        before = run_case(inputs, history, holdings, required)
        inputs.assumptions[ASSUMPTION] = changed
        after = run_case(inputs, history, holdings, required)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"prediction_commit": args.prediction_commit,
                      "input": ASSUMPTION, "old_pct": old * 100, "new_pct": changed * 100,
                      "before": before, "after": after}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
