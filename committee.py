"""Reviewed data boundary and draft escalation policy for the committee app."""
import json
from datetime import date
from hashlib import sha256
from math import isfinite
from pathlib import Path

from engine import INITIAL_VALUE, NAMES
from stress import AppleScenario, monitor

ROOT = Path(__file__).resolve().parent
VALUATION_DATE = date(2026, 9, 24)
REPORT_DATE = date(2026, 10, 19)
REVIEW_DATE = date(2026, 11, 26)
REFERENCE_PRICE = 335.92
PRICE_SOURCE = "https://investor.apple.com/stock-price/default.aspx"
PRICE_CROSS_CHECK = "https://finance.yahoo.com/quote/AAPL/history/"
DRAFT_LOSS_LIMIT_PCT = 0.25
DRAFT_RELATIVE_LIMIT_PP = 0.10
MAX_HOLDINGS_AGE = 60

REVIEWED_SNAPSHOTS = {
    "evidence/purdue-live-frozen-20261126T183448Z.json": "66bc3ac062c1d310b9662abb7d45c444586e4955023eb3fef774e28d7b281757",
    "evidence/phase3a-qualified-review.json": "2418947bfe8a27cface75d150809cc20f54451a1c4def0f1a1584aaec6468d56",
    "holdings.json": "0167726e24f343a23e2f6c8cc2b1f44847baa109e30058f818a1b9247feb1bd1",
    "visible-output.json": "b3b750a27ad82590f1a022a20f5d66c03d280a7752b50e7514bd0e1d1555b7d9",
    "locked-reserve-90-output.json": "d99fdf3484efaf2351e62487c6992ace1b424588787d592240261e2a174eb221",
    "apple_baseline.json": "e2bc500fc62a0db1893231de438f833409ea2d882aff89e3f7c42f199bb56614",
}


def reviewed_snapshot(name):
    try:
        payload = (ROOT / name).read_bytes()
    except OSError as exc:
        raise ValueError(f"Required snapshot unavailable: {name}.") from exc
    if sha256(payload).hexdigest() != REVIEWED_SNAPSHOTS[name]:
        raise ValueError(f"Snapshot differs from the reviewed version: {name}.")
    return json.loads(payload)


def prospective_report(cases, reference_price, history, holdings, as_of):
    if as_of < REVIEW_DATE or reference_price != REFERENCE_PRICE:
        raise ValueError("The verified September 24 reference close is required and must be available.")
    target = history["decisions"][-1]
    allocation = target["portfolios"][NAMES[2]]
    if (date.fromisoformat(target["date"]) > as_of or allocation["status"] != "Pass"
            or not allocation["checks"] or not all(row["pass"] for row in allocation["checks"])):
        raise ValueError("A verified, mandate-compliant historical target is required for the illustration.")
    return {
        name: monitor(AppleScenario(name, VALUATION_DATE, REPORT_DATE, reference_price, case["per_share"]),
                      allocation["weights"], holdings, as_of=as_of,
                      capital=INITIAL_VALUE, max_age_days=MAX_HOLDINGS_AGE)
        for name, case in cases.items()
    }


def escalation(reports, loss_limit_pct, relative_limit_pp):
    """Trigger review on any displayed scenario; positive thresholds use percent units."""
    if not reports or not all(isfinite(limit) and limit > 0 for limit in (loss_limit_pct, relative_limit_pp)):
        raise ValueError("Stress results and positive finite policy thresholds are required.")
    triggers = []
    for name, report in reports.items():
        portfolio = report["portfolio"]["stress_fraction"]
        benchmark = report["benchmark"]["stress_fraction"]
        if not all(isfinite(effect) for effect in (portfolio, benchmark)):
            raise ValueError("Scenario stress effects must be finite.")
        if -portfolio >= loss_limit_pct / 100:
            triggers.append(f"{name}: portfolio loss meets or exceeds the absolute limit.")
        if benchmark - portfolio >= relative_limit_pp / 100:
            triggers.append(f"{name}: portfolio underperformance meets or exceeds the relative limit.")
    return triggers
