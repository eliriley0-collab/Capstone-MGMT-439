"""Apply the last saved optimizer target as a hypothetical forward monitoring mix."""
from datetime import date
import json
from pathlib import Path

from engine import INITIAL_VALUE, NAMES
from stress import apple_scenarios, monitor

ROOT = Path(__file__).resolve().parent


def main():
    baseline = json.loads((ROOT / "visible-output.json").read_text())
    decision = baseline["decisions"][-1]
    allocation = decision["portfolios"][NAMES[2]]
    if allocation["status"] != "Pass":
        raise ValueError("No mandate-compliant target for the illustration.")
    holdings = json.loads((ROOT / "holdings.json").read_text())
    results = [monitor(case, allocation["weights"], holdings, as_of=date(2026, 11, 26),
                       capital=INITIAL_VALUE, max_age_days=60) for case in apple_scenarios()]
    print(json.dumps({"historical_target_date": decision["date"], "hypothetical": True,
                      "results": results}, indent=2))


if __name__ == "__main__":
    main()
