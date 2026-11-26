"""Prospective Apple common-equity repricing monitor for the Project 2 universe."""
from dataclasses import dataclass
from datetime import date
from math import fsum, isclose, isfinite

from apple import valuation_cases
from apple_inputs import notebook_inputs
from engine import BENCHMARK, TICKERS


@dataclass(frozen=True)
class AppleScenario:
    name: str
    valuation_date: date
    report_date: date
    reference_price: float
    value_per_share: float


def apple_scenarios():
    inputs = notebook_inputs()
    return [
        AppleScenario(name, date(2026, 9, 24), date(2026, 10, 19),
                      inputs.market_price, case["per_share"])
        for name, case in valuation_cases(inputs).items()
    ]


def monitor(scenario, portfolio, holdings, *, as_of, capital, max_age_days):
    """Report signed dollar and fractional effects at equal capital for both mixes."""
    if scenario.report_date < scenario.valuation_date or as_of < scenario.report_date:
        raise ValueError("Apple scenario was unavailable at the monitoring date.")
    if not isfinite(capital) or capital <= 0 or max_age_days < 0:
        raise ValueError("Positive finite capital and nonnegative holdings age required.")
    if (not isfinite(scenario.reference_price) or scenario.reference_price <= 0
            or not isfinite(scenario.value_per_share) or scenario.value_per_share < 0):
        raise ValueError("Invalid scenario price or valuation.")
    if set(portfolio) != set(TICKERS) or set(holdings) != set(TICKERS):
        raise ValueError("Portfolio and holdings must cover the complete ETF universe.")
    if any(not isfinite(weight) or weight < 0 for weight in portfolio.values()) or not isclose(
        fsum(portfolio.values()), 1, rel_tol=0, abs_tol=1e-10
    ):
        raise ValueError("Portfolio weights must be finite, long-only and sum to one.")

    exposures = {}
    for ticker in TICKERS:
        row = holdings[ticker]
        weight = row["weight"]
        if not row["source"] or not row["basis"] or not isfinite(weight) or not 0 <= weight <= 1:
            raise ValueError(f"{ticker}: invalid or unsupported AAPL exposure.")
        observed = date.fromisoformat(row["observed_on"])
        if observed > as_of:
            raise ValueError(f"{ticker}: source not yet verified on monitoring date.")
        if row["as_of"] is None:
            if ticker in {"VOO", "SPY"} or weight != 0:
                raise ValueError(f"{ticker}: dated holdings are required.")
        else:
            holdings_date = date.fromisoformat(row["as_of"])
            if holdings_date > observed:
                raise ValueError(f"{ticker}: holdings date follows source observation.")
            age = (as_of - holdings_date).days
            if not 0 <= age <= max_age_days:
                raise ValueError(f"{ticker}: future or stale holdings.")
        exposures[ticker] = weight

    shock = scenario.value_per_share / scenario.reference_price - 1

    def effect(weights):
        exposure = fsum(weights[ticker] * exposures[ticker] for ticker in TICKERS)
        return {"aapl_weight": exposure, "stress_fraction": exposure * shock,
                "stress_usd": capital * exposure * shock}

    return {
        "scenario": scenario.name, "monitoring_date": as_of.isoformat(),
        "valuation_date": scenario.valuation_date.isoformat(),
        "scenario_report_date": scenario.report_date.isoformat(),
        "reference_price_usd": scenario.reference_price,
        "scenario_value_usd": scenario.value_per_share,
        "apple_repricing_fraction": shock, "capital_usd": capital,
        "etf_aapl_weights": exposures,
        "portfolio": effect(portfolio), "benchmark": effect(dict(zip(TICKERS, BENCHMARK))),
    }
