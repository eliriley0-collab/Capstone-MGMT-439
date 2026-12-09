"""Objective audit of f502974. Run from the frozen checkout with its Python environment."""
import hashlib
import json
import math
import subprocess
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from aegis_risk import reverse_stress, scenario_reports
from ai_review import scenario_selection
from apple import valuation_cases
from apple_inputs import notebook_inputs
from committee import REVIEW_DATE, VALUATION_DATE, escalation, reviewed_snapshot
from recorded_review import load_recorded_review
from streamlit.testing.v1 import AppTest

ALLOWED = ("base", "downside")
PREDICTION = "2b64beff7c05c6cb73a8ba9d72dc43bbadc1c288"
BASELINE = "12cd1b326b2590c9d26f7dcd1950c3a13d271b6e"
RUN_SHA = "3c5c65c59ceab16aaba2bb1e7de1f2ebe0bd6f87b672ad07ad0d4bcb774b0b7b"

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

def near(a, b):
    assert math.isclose(a, b, abs_tol=1e-9, rel_tol=1e-12), (a, b)

def reject(fn, message):
    try:
        fn()
    except ValueError as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError(f"Expected rejection: {message}")

def policy(reports, required, limit=.25):
    return escalation({key: reports[key] for key in required}, limit, .10)

def main(locked_path):
    assert git("rev-parse", "HEAD").startswith("f502974")
    assert git("rev-parse", f"{PREDICTION}^") == BASELINE
    prediction = git("show", f"{PREDICTION}:docs/locked-prediction.md")
    assert all(term in prediction for term in (BASELINE, "36.8%", "35.0%", "8:01 PM", "AI-off"))
    assert not git("diff", "--name-only", BASELINE, "HEAD", "--", "apple.py", "apple_inputs.py",
                   "stress.py", "committee.py", "engine.py", "ai_review.py", "recorded_review.py",
                   "run_locked_handoff.py", "evidence/phase3a-qualified-review.json")
    payload = locked_path.read_bytes()
    assert hashlib.sha256(payload).hexdigest() == RUN_SHA
    locked = json.loads(payload)
    assert (locked["prediction_commit"], locked["input"], locked["old_pct"], locked["new_pct"]) == (
        PREDICTION, "products_gross_margin", 36.8, 35.0)
    required = scenario_selection(load_recorded_review(VALUATION_DATE))
    for stage in ("before", "after"):
        item = locked[stage]
        assert set(item["scenarios"]) == set(required)
        assert item["triggers"] == policy(item["scenarios"], required)
        assert item["committee_outcome"] == "Escalate to committee review"
        for name, row in item["scenarios"].items():
            assert row["monitoring_date"] == "2026-11-26"
            shock = row["scenario_value_usd"] / row["reference_price_usd"] - 1
            near(row["apple_repricing_fraction"], shock)
            for sleeve, expected in (("portfolio", .05 * .074), ("benchmark", .60 * .0737)):
                near(row[sleeve]["aapl_weight"], expected)
                near(row[sleeve]["stress_usd"], 100000 * expected * shock)
            print(f"Archive {stage:6} {name:14} DCF {row['scenario_value_usd']:.8f} "
                  f"pilot {row['portfolio']['stress_usd']:.8f} benchmark {row['benchmark']['stress_usd']:.8f}")
    print("PASS locked artifact identity, Git ancestry, independent arithmetic, and thresholds. No rerun.")

    holdings = reviewed_snapshot("holdings.json")
    history = reviewed_snapshot("visible-output.json")
    original = notebook_inputs()
    cases = valuation_cases(original)
    def stress(model_cases=cases, as_of=REVIEW_DATE, voo=None):
        return scenario_reports(model_cases, original.market_price, history, holdings, as_of, voo)
    reports = stress()
    downside = reports["downside"]
    gap = downside["portfolio"]["stress_fraction"] - downside["benchmark"]["stress_fraction"]
    assert gap > .001 and len(policy(reports, ALLOWED)) == 1
    print(f"PASS cross-component conflict: saved target passed historical mandate; downside loses "
          f"${-downside['portfolio']['stress_usd']:.2f} yet beats benchmark by {gap * 100:.3f} pp. Absolute limit governs.")
    reject(lambda: stress(as_of=date(2026, 11, 25)), "verified September 24")
    stress(as_of=date(2026, 11, 29))
    reject(lambda: stress(as_of=date(2026, 11, 30), voo=0.0), "stale holdings")
    bad_case = {**cases, "base": {**cases["base"], "per_share": float("nan")}}
    reject(lambda: stress(bad_case), "Invalid scenario")
    print("PASS shared-input guards: cutoff, last valid day, first stale day with zero exposure, and nonfinite DCF.")

    for scenario in reports.values():
        budget = reverse_stress(scenario, .25)
        near(budget.breach_price, 108.94702702702703)
        alternate = {**cases, "base": {**cases["base"], "per_share": budget.breach_price}}
        near(stress(alternate)["base"]["portfolio"]["stress_usd"], -250.0)
    assert reverse_stress(stress(voo=0.0)["base"], .25).breach_price is None
    opposing = stress(voo=.95)
    assert len(policy(opposing, ("downside",))) == 2
    print("PASS budget round trip, zero exposure, and two concurrent limit breaches in the hypothetical mix.")

    assert required == (*ALLOWED, "higher_ai_cost")
    assert policy(reports, ALLOWED) == policy(reports, required)
    print("PASS genuine approved response expands required monitoring at frozen defaults; absolute downside still governs.")
    probe = notebook_inputs()
    probe.assumptions["products_gross_margin"] = .20
    stress_probe = stress(valuation_cases(probe), voo=.06)
    assert not policy(stress_probe, ALLOWED, .33)
    assert policy(stress_probe, required, .33) == [
        "higher_ai_cost: portfolio loss meets or exceeds the absolute limit."]
    print("PASS separate AI counterfactual at 20% margin, 6% VOO and 0.33% limit (exploratory). "
          + ", ".join(f"{name} {stress_probe[name]['portfolio']['stress_usd']:.2f} USD" for name in required))
    print("Only the human-approved scenario set changes between these policy evaluations.")

    app = AppTest.from_file("capstone_app.py").run()
    for section in ("Research", "Portfolio", "Intelligence", "Validation", "Overview"):
        app.button(key=f"mainnav:{section}").click().run()
        assert not (app.error or app.exception), section
    with patch("aegis_ui.date") as clock:
        clock.today.return_value = date(2026, 12, 8)
        clock.fromisoformat.side_effect = date.fromisoformat
        app.selectbox(key="monitor_mode").set_value("Current monitoring").run()
    assert "stale holdings" in app.warning[0].value
    assert [metric.value for metric in app.metric][1:] == ["Withheld"] * 3
    print("PASS all five credential-free app pages; stale Current monitoring withholds all three decision metrics.")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
