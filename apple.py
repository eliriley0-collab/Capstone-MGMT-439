"""Standalone financial calculations extracted from the October 19 notebook."""
import copy

import pandas as pd


def net_working_capital(row):

    operating_assets = (
        row["accounts_receivable"]
        + row["vendor_receivables"]
        + row["inventory"]
        + row["other_current_assets"]
    )

    operating_liabilities = (
        row["accounts_payable"]
        + row["other_current_liabilities"]
        + row["deferred_revenue"]
    )

    return operating_assets - operating_liabilities


def forecast_financials(
    model_assumptions,
    starting_position, drivers, tax_payable
):

    previous = copy.deepcopy(starting_position)

    forecast = []

    for year in range(2027, 2032):

        row = {"Year": year}

        # ----------------------------------------
        # INCOME STATEMENT
        # ----------------------------------------

        row["products"] = (
            previous["products"]
            * (1 + model_assumptions["products_growth"])
        )

        row["services"] = (
            previous["services"]
            * (1 + model_assumptions["services_growth"])
        )

        row["revenue"] = (
            row["products"] + row["services"]
        )

        row["product_cogs"] = (
            row["products"]
            * (1 - model_assumptions["products_gross_margin"])
        )

        row["service_cogs"] = (
            row["services"]
            * (1 - model_assumptions["services_gross_margin"])
        )

        row["gross_profit"] = (
            row["revenue"]
            - row["product_cogs"]
            - row["service_cogs"]
        )

        row["rd"] = (
            row["revenue"]
            * model_assumptions["rd_pct_revenue"]
        )

        row["sga"] = (
            row["gross_profit"]
            * model_assumptions["sga_pct_gross_profit"]
        )

        row["ebit"] = (
            row["gross_profit"]
            - row["rd"]
            - row["sga"]
        )

        row["interest_expense"] = (
            previous["debt"]
            * model_assumptions["debt_interest_rate"]
        )

        row["pretax_income"] = (
            row["ebit"] - row["interest_expense"]
        )

        row["taxes"] = (
            max(row["pretax_income"], 0)
            * model_assumptions["tax_rate"]
        )

        row["net_income"] = (
            row["pretax_income"] - row["taxes"]
        )

        # ----------------------------------------
        # CAPITAL INVESTMENT
        # ----------------------------------------

        row["depreciation"] = (
            previous["ppe"]
            * drivers["da_pct_ppe"]
        )

        row["capex"] = (
            row["revenue"]
            * model_assumptions["capex_pct_revenue"]
        )

        row["ppe"] = (
            previous["ppe"]
            + row["capex"]
            - row["depreciation"]
        )

        # ----------------------------------------
        # OPERATING BALANCE SHEET
        # ----------------------------------------

        row["accounts_receivable"] = (
            row["revenue"]
            * drivers["ar_pct_revenue"]
        )

        row["vendor_receivables"] = (
            row["product_cogs"]
            * drivers["vendor_ar_pct_product_cogs"]
        )

        row["inventory"] = (
            row["product_cogs"]
            * drivers["inventory_days"] / 365
        )

        row["other_current_assets"] = (
            row["revenue"]
            * drivers["other_ca_pct_revenue"]
        )

        row["accounts_payable"] = (
            row["product_cogs"]
            * drivers["ap_pct_product_cogs"]
        )

        row["other_current_liabilities"] = (
            row["revenue"]
            * drivers["other_cl_pct_revenue"]
            + tax_payable
        )

        row["deferred_revenue"] = (
            row["services"]
            * drivers["deferred_pct_services"]
        )

        row["other_noncurrent_assets"] = (
            previous["other_noncurrent_assets"]
        )

        row["other_noncurrent_liabilities"] = (
            previous["other_noncurrent_liabilities"]
        )

        row["debt"] = previous["debt"]

        row["securities"] = previous["securities"]

        # ----------------------------------------
        # WORKING CAPITAL
        # ----------------------------------------

        row["nwc"] = net_working_capital(row)

        previous_nwc = net_working_capital(previous)

        row["change_nwc"] = (
            row["nwc"] - previous_nwc
        )

        # ----------------------------------------
        # CASH FLOW STATEMENT
        # ----------------------------------------

        row["cfo"] = (
            row["net_income"]
            + row["depreciation"]
            - row["change_nwc"]
        )

        row["cfi"] = -row["capex"]

        row["cash_available"] = (
            row["cfo"] + row["cfi"]
        )

        row["distributions"] = (
            max(row["cash_available"], 0)
            * model_assumptions["payout_ratio"]
        )

        row["cff"] = -row["distributions"]

        row["cash_change"] = (
            row["cfo"]
            + row["cfi"]
            + row["cff"]
        )

        row["cash"] = (
            previous["cash"] + row["cash_change"]
        )

        row["equity"] = (
            previous["equity"]
            + row["net_income"]
            - row["distributions"]
        )

        # ----------------------------------------
        # FREE CASH FLOW TO THE FIRM
        # ----------------------------------------

        row["nopat"] = (
            row["ebit"]
            * (1 - model_assumptions["tax_rate"])
        )

        row["fcff"] = (
            row["nopat"]
            + row["depreciation"]
            - row["capex"]
            - row["change_nwc"]
        )

        # ----------------------------------------
        # BALANCE SHEET RECONCILIATION
        # ----------------------------------------

        row["total_assets"] = (
            row["cash"]
            + row["securities"]
            + row["accounts_receivable"]
            + row["vendor_receivables"]
            + row["inventory"]
            + row["other_current_assets"]
            + row["ppe"]
            + row["other_noncurrent_assets"]
        )

        row["total_liabilities_equity"] = (
            row["accounts_payable"]
            + row["other_current_liabilities"]
            + row["deferred_revenue"]
            + row["debt"]
            + row["other_noncurrent_liabilities"]
            + row["equity"]
        )

        row["balance_difference"] = (
            row["total_assets"]
            - row["total_liabilities_equity"]
        )

        forecast.append(row)

        previous = row

    return pd.DataFrame(forecast).set_index("Year")


def calculate_dcf(
    inputs,
    scenario_assumptions=None,
    discount_rate=None,
    terminal_growth=None,
    terminal_roic=None
):

    a = copy.deepcopy(inputs.assumptions)

    if scenario_assumptions is not None:
        a.update(scenario_assumptions)

    r = inputs.wacc if discount_rate is None else discount_rate

    g = (
        a["terminal_growth"]
        if terminal_growth is None
        else terminal_growth
    )

    roic = (
        a["terminal_roic"]
        if terminal_roic is None
        else terminal_roic
    )

    if r <= g:
        raise ValueError(
            "WACC must exceed terminal growth."
        )

    if roic <= g:
        raise ValueError(
            "Terminal ROIC must exceed terminal growth."
        )

    forecast = forecast_financials(a, inputs.opening, inputs.drivers, inputs.tax_payable)

    # ----------------------------------------
    # DISCOUNT FIVE YEARS OF FCFF
    # ----------------------------------------

    pv_fcff = 0.0

    for period, fcff in enumerate(
        forecast["fcff"].values,
        start=1
    ):

        pv_fcff += fcff / ((1 + r) ** period)

    # ----------------------------------------
    # TERMINAL VALUE
    # ----------------------------------------

    final_nopat = forecast["nopat"].iloc[-1]

    terminal_nopat = (
        final_nopat * (1 + g)
    )

    # Sustainable reinvestment:
    # Reinvestment Rate = Growth / ROIC

    terminal_reinvestment_rate = g / roic

    terminal_fcff = (
        terminal_nopat
        * (1 - terminal_reinvestment_rate)
    )

    terminal_value = (
        terminal_fcff / (r - g)
    )

    pv_terminal_value = (
        terminal_value / ((1 + r) ** 5)
    )

    # ----------------------------------------
    # ENTERPRISE VALUE
    # ----------------------------------------

    enterprise_value = (
        pv_fcff + pv_terminal_value
    )

    # ----------------------------------------
    # ENTERPRISE-TO-EQUITY BRIDGE
    # ----------------------------------------

    required_operating_cash = 10000.0

    excess_cash = max(
        inputs.opening["cash"] - required_operating_cash,
        0
    )

    financial_assets = (
        inputs.opening["securities"] + excess_cash
    )

    equity_value = (
        enterprise_value
        + financial_assets
        - inputs.opening["debt"]
    )

    intrinsic_value = (
        equity_value / inputs.diluted_shares
    )

    terminal_share = (
        pv_terminal_value / enterprise_value
        if enterprise_value != 0
        else float("nan")
    )

    return {
        "forecast": forecast,
        "wacc": r,
        "terminal_growth": g,
        "terminal_roic": roic,
        "pv_fcff": pv_fcff,
        "terminal_fcff": terminal_fcff,
        "terminal_value": terminal_value,
        "pv_terminal_value": pv_terminal_value,
        "enterprise_value": enterprise_value,
        "financial_assets": financial_assets,
        "debt": inputs.opening["debt"],
        "equity_value": equity_value,
        "shares": inputs.diluted_shares,
        "per_share": intrinsic_value,
        "terminal_share": terminal_share
    }


def reverse_dcf(inputs, target_price):

    low = 0.0
    high = min(inputs.wacc - 0.000001, 0.249)

    low_value = calculate_dcf(inputs,
        terminal_growth=low
    )["per_share"]

    high_value = calculate_dcf(inputs,
        terminal_growth=high
    )["per_share"]

    if not (low_value <= target_price <= high_value):
        return None

    for _ in range(100):

        midpoint = (low + high) / 2

        estimated_price = calculate_dcf(inputs,
            terminal_growth=midpoint
        )["per_share"]

        if estimated_price < target_price:
            low = midpoint
        else:
            high = midpoint

    return (low + high) / 2


def company_multiples(company):

    equity_market_value = (
        company["price"] * company["shares"]
    )

    enterprise_value = (
        equity_market_value
        + company["debt"]
        - company["cash_securities"]
    )

    return {
        "EV/EBIT": (
            enterprise_value / company["ebit"]
        ),
        "P/E": (
            equity_market_value / company["earnings"]
        )
    }


def valuation_cases(inputs):
    base = calculate_dcf(inputs)

    downside_assumptions = {
        "products_growth": -0.02,
        "services_growth": 0.06,
        "products_gross_margin": 0.34,
        "services_gross_margin": 0.72
    }

    downside = calculate_dcf(inputs,
        scenario_assumptions=downside_assumptions,
        terminal_growth=0.02,
        terminal_roic=0.20
    )

    # Upside:
    # Stronger hardware demand.
    # Continued Services expansion.
    # Higher margins and returns.

    upside_assumptions = {
        "products_growth": 0.06,
        "services_growth": 0.12,
        "products_gross_margin": 0.38,
        "services_gross_margin": 0.76
    }

    upside = calculate_dcf(inputs,
        scenario_assumptions=upside_assumptions,
        terminal_growth=0.035,
        terminal_roic=0.30
    )

    # AI investment cost pressure:
    # Higher R&D and capital expenditures.

    ai_cost_assumptions = {
        "rd_pct_revenue": 0.11,
        "capex_pct_revenue": 0.05
    }

    ai_cost = calculate_dcf(inputs,
        scenario_assumptions=ai_cost_assumptions
    )
    return {"downside": downside, "base": base, "upside": upside, "higher_ai_cost": ai_cost}


def peer_valuation(apple_peer, meta_peer):
    meta_multiples = company_multiples(meta_peer)

    apple_multiples = company_multiples(apple_peer)

    apple_value_ev_ebit = (
        meta_multiples["EV/EBIT"] * apple_peer["ebit"]
        - apple_peer["debt"]
        + apple_peer["cash_securities"]
    ) / apple_peer["shares"]

    apple_value_pe = (
        meta_multiples["P/E"]
        * apple_peer["earnings"]
        / apple_peer["shares"]
    )
    return {"apple_multiples": apple_multiples, "meta_multiples": meta_multiples,
            "ev_ebit_per_share": apple_value_ev_ebit, "pe_per_share": apple_value_pe}


def sensitivity_grid(inputs):
    wacc_values = [
        0.08,
        0.09,
        0.10,
        0.11,
        0.12
    ]

    growth_values = [
        0.02,
        0.025,
        0.03,
        0.035,
        0.04
    ]

    sensitivity = pd.DataFrame(
        index=[f"{x:.1%}" for x in wacc_values],
        columns=[f"{x:.1%}" for x in growth_values],
        dtype=float
    )

    for discount_rate in wacc_values:

        for growth_rate in growth_values:

            result = calculate_dcf(inputs,
                discount_rate=discount_rate,
                terminal_growth=growth_rate
            )

            sensitivity.loc[
                f"{discount_rate:.1%}",
                f"{growth_rate:.1%}"
            ] = result["per_share"]
    return sensitivity
