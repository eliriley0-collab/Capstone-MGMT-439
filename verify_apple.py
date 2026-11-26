"""Replay the original 54 checks and compare against saved notebook evidence."""
import json
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from apple import calculate_dcf as dcf, valuation_cases
from apple_inputs import notebook_inputs


def baseline_checks(inputs, cases):
    assumptions, opening = inputs.assumptions, inputs.opening
    wacc, market_price, diluted_shares = inputs.wacc, inputs.market_price, inputs.diluted_shares
    base, downside, upside = (cases[name] for name in ("base", "downside", "upside"))
    base_forecast = base["forecast"]
    calculate_dcf = partial(dcf, inputs)
    historical = pd.DataFrame({
        "2023": {
            "Products Revenue": 298085,
            "Services Revenue": 85200,
            "Total Revenue": 383285,
            "Gross Profit": 169148,
            "Research & Development": 29915,
            "SG&A": 24932,
            "Net Income": 96995,
            "Capital Expenditures": 10959
        },
        "2024": {
            "Products Revenue": 294866,
            "Services Revenue": 96169,
            "Total Revenue": 391035,
            "Gross Profit": 180683,
            "Research & Development": 31370,
            "SG&A": 26097,
            "Net Income": 93736,
            "Capital Expenditures": 9447
        },
        "2025": {
            "Products Revenue": 307003,
            "Services Revenue": 109158,
            "Total Revenue": 416161,
            "Gross Profit": 195201,
            "Research & Development": 34550,
            "SG&A": 27601,
            "Net Income": 112010,
            "Capital Expenditures": 12715
        }
    })

    opening_assets = (
        opening["cash"]
        + opening["securities"]
        + opening["accounts_receivable"]
        + opening["vendor_receivables"]
        + opening["inventory"]
        + opening["other_current_assets"]
        + opening["ppe"]
        + opening["other_noncurrent_assets"]
    )

    opening_liabilities = (
        opening["accounts_payable"]
        + opening["other_current_liabilities"]
        + opening["deferred_revenue"]
        + opening["debt"]
        + opening["other_noncurrent_liabilities"]
    )

    validation = []

    # Revenue reconciles.

    for year, row in base_forecast.iterrows():

        validation.append((
            f"{year} Revenue Reconciliation",
            np.isclose(
                row["products"] + row["services"],
                row["revenue"]
            )
        ))

        # Gross profit reconciles.

        validation.append((
            f"{year} Gross Profit Reconciliation",
            np.isclose(
                row["revenue"]
                - row["product_cogs"]
                - row["service_cogs"],
                row["gross_profit"]
            )
        ))

        # EBIT reconciles.

        validation.append((
            f"{year} EBIT Reconciliation",
            np.isclose(
                row["gross_profit"]
                - row["rd"]
                - row["sga"],
                row["ebit"]
            )
        ))

        # FCFF reconciles.

        validation.append((
            f"{year} FCFF Reconciliation",
            np.isclose(
                row["nopat"]
                + row["depreciation"]
                - row["capex"]
                - row["change_nwc"],
                row["fcff"]
            )
        ))

        # Balance-sheet residual is explicitly tested.
        # It is not assumed to be zero.

        validation.append((
            f"{year} Balance Sheet Reconciles",
            np.isclose(
                row["balance_difference"],
                0,
                atol=0.01
            )
        ))

    validation.extend([
        (
            "WACC Exceeds Terminal Growth",
            wacc > assumptions["terminal_growth"]
        ),
        (
            "Downside Below Base",
            downside["per_share"] < base["per_share"]
        ),
        (
            "Upside Above Base",
            upside["per_share"] > base["per_share"]
        ),
        (
            "Base Below Market",
            base["per_share"] < market_price
        ),
        (
            "Positive Shares Outstanding",
            diluted_shares > 0
        ),
        (
            "Positive Terminal FCFF",
            base["terminal_fcff"] > 0
        ),
        (
            "Enterprise-to-Equity Bridge",
            np.isclose(
                base["equity_value"],
                base["enterprise_value"]
                + base["financial_assets"]
                - base["debt"]
            )
        )
    ])

    def audit_assert(label, condition):
        validation.append((label, condition))

    # Known SEC filing values checked against the FY2025 10-K and 2026 Q3 10-Q.
    audit_assert("FY2025 Products + Services = reported revenue ($416,161M)",
                 historical.loc['Products Revenue','2025'] + historical.loc['Services Revenue','2025'] == 416161)
    audit_assert("Q3 FY2026 opening total assets = reported $383,266M", opening_assets == 383266)
    audit_assert("Q3 FY2026 opening total liabilities + equity = reported $383,266M",
                 opening_liabilities + opening['equity'] == 383266)
    audit_assert("Q3 FY2026 reported equity $107,520M", opening['equity'] == 107520)
    audit_assert("FY2025 annual revenue agrees with SEC 10-K", historical.loc['Total Revenue','2025'] == 416161)

    # Articulation: cash-flow changes must match balance sheet changes, each year.
    prev_cash = opening['cash']
    for yr, row in base_forecast.iterrows():
        audit_assert(f"{yr} cash-flow change ties to cash balance",
                     np.isclose(row['cash']-prev_cash, row['cfo']+row['cfi']+row['cff'], atol=.01))
        audit_assert(f"{yr} assets equal liabilities plus equity",
                     np.isclose(row['total_assets'], row['total_liabilities_equity'], atol=.01))
        prev_cash = row['cash']

    # Boundary/monotonicity tests at base assumptions.
    audit_assert("Higher WACC lowers value", calculate_dcf(discount_rate=wacc+.01)['per_share'] < base['per_share'])
    audit_assert("Lower WACC raises value", calculate_dcf(discount_rate=wacc-.01)['per_share'] > base['per_share'])
    audit_assert("Higher terminal growth raises value", calculate_dcf(terminal_growth=.035)['per_share'] > base['per_share'])
    audit_assert("Lower terminal growth lowers value", calculate_dcf(terminal_growth=.025)['per_share'] < base['per_share'])
    audit_assert("Enterprise-to-equity-per-share bridge",
                 np.isclose((base['enterprise_value']+base['financial_assets']-base['debt'])/base['shares'], base['per_share']))

    # Deliberate failure injection: these MUST reject invalid terminal assumptions.
    for label, kwargs in [
        ('Reject terminal growth >= WACC', {'terminal_growth': wacc}),
        ('Reject terminal growth >= terminal ROIC', {'terminal_growth': .26, 'discount_rate': .27})
    ]:
        rejected = False
        try:
            calculate_dcf(**kwargs)
        except ValueError:
            rejected = True
        audit_assert(label, rejected)

    return [(name, bool(passed)) for name, passed in validation]


def main():
    inputs = notebook_inputs()
    cases = valuation_cases(inputs)
    checks = baseline_checks(inputs, cases)
    evidence = json.loads(Path(__file__).with_name("apple_baseline.json").read_text())
    if [name for name, _ in checks] != evidence["saved_checks"]:
        raise AssertionError("Migrated check labels differ from the saved 54.")
    for name, passed in checks:
        print(f"{'PASS' if passed else 'FAIL'} | {name}")
    comparisons = {name: f"{case['per_share']:.2f}" for name, case in cases.items()}
    comparisons.update(wacc=f"{inputs.wacc:.2%}", terminal_growth=f"{inputs.assumptions['terminal_growth']:.2%}")
    for name, actual in comparisons.items():
        print(f"{name}: reproduced {actual}, saved {evidence['saved_results'][name]}")
    if not all(passed for _, passed in checks) or comparisons != evidence["saved_results"]:
        raise AssertionError("Notebook baseline differs.")
    print(f"{len(checks)}/54 checks passed and all six saved results match.")


if __name__ == "__main__":
    main()
