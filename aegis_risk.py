"""AEGIS decision analytics over the verified common-equity stress reports."""
from dataclasses import dataclass
from math import isfinite
from typing import Optional

from committee import MAX_HOLDINGS_AGE, REPORT_DATE, VALUATION_DATE, prospective_report
from engine import INITIAL_VALUE, TICKERS
from stress import AppleScenario, monitor


@dataclass(frozen=True)
class RiskBudget:
    breach_price: Optional[float]
    loss_usd: float
    remaining_usd: float
    utilization: float


def reverse_stress(report, loss_limit_pct):
    """Solve exposure × (1 − valuation / reference) = absolute loss limit."""
    if not isfinite(loss_limit_pct) or loss_limit_pct <= 0:
        raise ValueError("The absolute loss limit must be positive and finite.")
    exposure = report["portfolio"]["aapl_weight"]
    limit = loss_limit_pct / 100
    capital = report["capital_usd"]
    loss = max(0.0, -report["portfolio"]["stress_usd"])
    breach = None
    if exposure >= limit:
        breach = report["reference_price_usd"] * (1 - limit / exposure)
    return RiskBudget(breach, loss, capital * limit - loss, loss / (capital * limit))


def scenario_reports(cases, reference, history, holdings, as_of, voo_weight=None):
    """Keep the original target gate and reuse the same monitor for sandbox weights."""
    verified = prospective_report(cases, reference, history, holdings, as_of)
    if voo_weight is None:
        return verified
    if not isfinite(voo_weight) or not 0 <= voo_weight <= .95:
        raise ValueError("The hypothetical mix requires long-only weights and at least 5% BIL.")
    weights = dict.fromkeys(TICKERS, 0.0)
    weights.update(VOO=voo_weight, BIL=1 - voo_weight)
    return {
        name: monitor(AppleScenario(name, VALUATION_DATE, REPORT_DATE, reference, case["per_share"]),
                      weights, holdings, as_of=as_of, capital=INITIAL_VALUE,
                      max_age_days=MAX_HOLDINGS_AGE)
        for name, case in cases.items()
    }
