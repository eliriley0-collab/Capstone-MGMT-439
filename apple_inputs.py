"""Frozen October 19 notebook inputs. Amounts in USD millions unless noted."""
from dataclasses import dataclass


@dataclass
class AppleInputs:
    assumptions: dict
    opening: dict
    drivers: dict
    tax_payable: float
    wacc: float
    market_price: float
    diluted_shares: float


def notebook_inputs():
    assumptions = {
        "products_growth": 0.04,
        "services_growth": 0.10,
        "products_gross_margin": 0.368,
        "services_gross_margin": 0.754,
        "rd_pct_revenue": 0.09,
        "sga_pct_gross_profit": 0.145,
        "capex_pct_revenue": 0.035,
        "tax_rate": 0.18,
        "terminal_growth": 0.03,
        "terminal_roic": 0.25,
        "debt_interest_rate": 0.035,
        "payout_ratio": 0.85
    }

    products_ltm = 307003 + 272629 - 233287
    services_ltm = 109158 + 91728 - 80408

    revenue_ltm = products_ltm + services_ltm

    # Latest balance sheet inputs used in the project.
    # These represent the reported starting point, not a
    # fully reported September 24, 2026 balance sheet.

    opening = {
        "products": products_ltm,
        "services": services_ltm,
        "cash": 39544.0,
        "securities": 22855.0 + 84118.0,
        "accounts_receivable": 31398.0,
        "vendor_receivables": 27509.0,
        "inventory": 11092.0,
        "other_current_assets": 17420.0,
        "ppe": 51431.0,
        "other_noncurrent_assets": 20342.0 + 77557.0,
        "accounts_payable": 64525.0,
        "other_current_liabilities": 62259.0,
        "deferred_revenue": 9538.0,
        "debt": 1997.0 + 11007.0 + 71340.0,
        "other_noncurrent_liabilities": 55080.0,
        "equity": 107520.0
    }

    ltm_product_cogs = 194116 + 163810 - 147097
    ltm_service_cogs = 26844 + 21765 - 19738

    ltm_depreciation = 11698 + 9973 - 8571

    drivers = {
        "ar_pct_revenue":
            opening["accounts_receivable"] / revenue_ltm,

        "vendor_ar_pct_product_cogs":
            opening["vendor_receivables"] / ltm_product_cogs,

        "inventory_days":
            opening["inventory"] / ltm_product_cogs * 365,

        "other_ca_pct_revenue":
            opening["other_current_assets"] / revenue_ltm,

        "ap_pct_product_cogs":
            opening["accounts_payable"] / ltm_product_cogs,

        "other_cl_pct_revenue":
            (opening["other_current_liabilities"] - 13016)
            / revenue_ltm,

        "deferred_pct_services":
            opening["deferred_revenue"] / services_ltm,

        "da_pct_ppe":
            ltm_depreciation / opening["ppe"]
    }

    tax_payable = 13016.0

    risk_free_rate = 0.0518
    beta = 1.20
    equity_risk_premium = 0.0423
    debt_spread = 0.0075

    market_price = 335.92

    basic_shares = 14594.18

    dilution_proxy = 14714.676 - 14656.11

    diluted_shares = basic_shares + dilution_proxy

    cost_of_equity = (
        risk_free_rate
        + beta * equity_risk_premium
    )

    cost_of_debt = (
        risk_free_rate + debt_spread
    )

    market_cap = (
        market_price * basic_shares
    )

    debt = opening["debt"]

    equity_weight = (
        market_cap / (market_cap + debt)
    )

    debt_weight = (
        debt / (market_cap + debt)
    )

    wacc = (
        equity_weight * cost_of_equity
        + debt_weight
        * cost_of_debt
        * (1 - assumptions["tax_rate"])
    )
    return AppleInputs(assumptions, opening, drivers, tax_payable, wacc, market_price, diluted_shares)


def notebook_peer_inputs():
    apple_peer = {
        "price": 335.92,
        "shares": 14608.963,
        "debt": 84344.0,
        "cash_securities": 146517.0,
        "ebit": 133050 + 122432 - 100623,
        "earnings": 112010 + 101464 - 84544
    }

    meta_peer = {
        "price": 777.59,
        "shares": 2206.0 + 342.0,
        "debt": 83664.0,
        "cash_securities": 15462.0 + 74798.0,
        "ebit": 83276.0 + 41647.0 - 37997.0,
        "earnings": 60458.0 + 42621.0 - 34981.0
    }
    return apple_peer, meta_peer
