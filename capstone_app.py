"""Integrated investment committee foundation. Run with streamlit run capstone_app.py."""
from datetime import date
from math import isfinite

import pandas as pd
import streamlit as st

from ai_panel import review_panel
from ai_review import scenario_selection
from apple import peer_valuation, reverse_dcf, sensitivity_grid, valuation_cases
from apple_inputs import notebook_inputs, notebook_peer_inputs
from committee import (DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP, MAX_HOLDINGS_AGE,
                       PRICE_CROSS_CHECK, PRICE_SOURCE, REFERENCE_PRICE, REVIEW_DATE, ROOT, VALUATION_DATE, escalation,
                       prospective_report, reviewed_snapshot)
from engine import INITIAL_VALUE, NAMES, Settings, demo_data, evaluate, performance
from verify_apple import baseline_checks

st.set_page_config(page_title="Investment Committee | FIN 439", page_icon="📊", layout="wide")
st.title("Investment Committee")
st.caption("FIN / MGMT 439  ·  Apple valuation & ETF pilot  ·  Phase 3A")

SECTIONS = ("Committee Overview", "Corporate Valuation", "Portfolio Analysis",
            "Integrated Stress Analysis", "Validation and Provenance")
LABELS = {"downside": "Downside", "base": "Base", "upside": "Upside",
          "higher_ai_cost": "Higher AI cost"}
ERRORS = (ValueError, KeyError, TypeError, IndexError, ArithmeticError)


def pct(value):
    return f"{value:.2%}"


@st.cache_data
def apple_baseline(inputs, evidence):
    cases = valuation_cases(inputs)
    checks = baseline_checks(inputs, cases)
    actual = {name: f"{case['per_share']:.2f}" for name, case in cases.items()}
    actual.update(wacc=pct(inputs.wacc), terminal_growth=pct(inputs.assumptions["terminal_growth"]))
    if ([name for name, _ in checks] != evidence["saved_checks"]
            or not all(passed for _, passed in checks) or actual != evidence["saved_results"]):
        raise ValueError("Apple baseline verification failed.")
    return cases, checks


def validate_current_cases(cases):
    if set(cases) != set(LABELS) or any(
        not isfinite(case["per_share"]) or case["per_share"] < 0
        or not isfinite(case["terminal_fcff"]) or case["terminal_fcff"] <= 0
        or not case["forecast"]["balance_difference"].abs().le(.01).all()
        for case in cases.values()
    ):
        raise ValueError("Current valuation cases failed finite-value, terminal cash flow, or balance-sheet checks.")


@st.cache_data
def scenario_model(inputs):
    cases = valuation_cases(inputs)
    validate_current_cases(cases)
    return cases, reverse_dcf(inputs, inputs.market_price), sensitivity_grid(inputs)


def portfolio_results(result):
    metrics, growth = performance(result)
    if not metrics.empty:
        growth.index = pd.to_datetime(growth.index)
        st.line_chart(growth * INITIAL_VALUE, x_label="Date", y_label="Simulated value (USD)")
        st.dataframe(metrics.apply(lambda column: column.map(pct)), width="stretch")
    else:
        st.info("No complete common performance period is available.")
    decisions = {row["date"]: row for row in result["decisions"]}
    st.subheader("Allocations and mandate checks")
    selected = st.selectbox("Rebalance date", list(decisions), index=len(decisions) - 1)
    decision = decisions[selected]
    st.caption(f"Information cutoff {decision['asof']} · estimated risk cap {pct(decision['risk_cap'])}")
    portfolios = decision["portfolios"]
    st.dataframe(pd.DataFrame([
        {"Strategy": name, "Status": row["status"],
         **{ticker: pct(weight) for ticker, weight in row.get("weights", {}).items()}}
        for name, row in portfolios.items()
    ]).fillna("—"), hide_index=True, width="stretch")
    optimized = portfolios[NAMES[2]]
    if optimized["status"] == "Pass":
        st.dataframe(pd.DataFrame(optimized["checks"]).rename(columns={
            "rule": "Rule", "value": "Observed", "limit": "Limit", "pass": "Passed"
        }), hide_index=True, width="stretch")
    else:
        st.warning(f"{optimized['status']}. No optimized allocation was issued.")


def overview(baseline, history):
    st.header("Committee Overview")
    st.info("Committee question: should the ETF paper pilot use Apple look-through risk as an escalation signal?")
    st.write("Project 1 concluded **WATCH / DEFER** on direct Apple initiation. Project 2 proposed a "
             "**12-month, $100,000 simulated ETF pilot with zero real capital**. System approval is pending.")
    metrics, _ = performance(history)
    columns = st.columns(4)
    columns[0].metric("Apple base DCF", f"${baseline['base']['per_share']:.2f}")
    columns[1].metric("Apple reference close", f"${REFERENCE_PRICE:.2f}")
    columns[2].metric("Optimizer historical net return", pct(metrics.loc[NAMES[2], "Annualized net"]))
    columns[3].metric("Optimizer historical volatility", pct(metrics.loc[NAMES[2], "Realized vol."]))
    st.subheader("Mandate")
    st.write("VOO, SPY, BND, VB and BIL. Long-only, 5% estimated annual net return target, "
             "5% minimum T-bill reserve, 10 bp trading cost setting, and volatility capped at the "
             "60% SPY / 40% BND benchmark. Annual rebalances stop when the mandate is infeasible.")
    st.subheader("Data status and limits")
    st.write("Apple is valued as of September 24, 2026 using June-quarter opening balances. "
             "Historical portfolio results end September 30, 2026 and cover 23 monthly holding returns. "
             "The prospective monitor checks holdings freshness at the selected monitoring date.")
    st.write("The valuation remains sensitive to terminal assumptions, the diluted-share proxy and capital "
             "costs. The portfolio record has two annual decisions. Isolated Apple repricing omits spillovers.")


def corporate(inputs, baseline, checks):
    st.header("Corporate Valuation")
    st.caption("September 24, 2026 valuation · October 19 source notebook · USD per share")
    st.subheader("Operating assumptions")
    sliders = (
        ("products_growth", "Products revenue growth (%)", -10.0, 20.0),
        ("services_growth", "Services revenue growth (%)", -10.0, 30.0),
        ("products_gross_margin", "Products gross margin (%)", 20.0, 60.0),
        ("services_gross_margin", "Services gross margin (%)", 50.0, 90.0),
        ("rd_pct_revenue", "R&D / revenue (%)", 2.0, 18.0),
        ("capex_pct_revenue", "Capex / revenue (%)", 1.0, 12.0),
    )
    columns = st.columns(3)
    for index, (key, label, lower, upper) in enumerate(sliders):
        raw_value = columns[index % len(columns)].slider(
            label, lower, upper, round(inputs.assumptions[key] * 100, 2), step=.1,
            key=f"operating_{key}", on_change=store_operating, args=(key,)
        )
        inputs.assumptions[key] = round(raw_value / 100, 6)
    cases, implied, grid = scenario_model(inputs)
    st.caption("Downside and upside retain their original segment growth and margin overrides. "
               "Higher AI cost retains its original R&D and Capex overrides.")
    st.dataframe(pd.DataFrame([
        {"Scenario": LABELS[name], "Frozen baseline": f"${baseline[name]['per_share']:.2f}",
         "Current model": f"${case['per_share']:.2f}", "WACC": pct(case["wacc"]),
         "Terminal growth": pct(case["terminal_growth"])}
        for name, case in cases.items()
    ]), hide_index=True, width="stretch")
    st.metric("Reverse DCF market-implied terminal growth", "No solution in model range" if implied is None else pct(implied))
    st.caption("Reverse DCF holds the current explicit forecast and terminal ROIC fixed.")
    st.subheader("WACC × terminal growth sensitivity")
    st.dataframe(grid.style.format("${:.2f}"), width="stretch")
    st.caption("Rows are WACC. Columns are terminal growth.")
    peer = peer_valuation(*notebook_peer_inputs())
    st.caption(f"Qualified single-peer references: Meta EV/EBIT ${peer['ev_ebit_per_share']:.2f} "
               f"and P/E ${peer['pe_per_share']:.2f} per Apple share.")
    st.success(f"{len(checks)}/54 checks passed on the frozen Apple baseline.")
    st.caption("Interactive results are exploratory. Stress monitoring validates the current cases separately.")


def store_operating(key):
    st.session_state.setdefault("operating_values", {})[key] = round(
        st.session_state[f"operating_{key}"] / 100, 6)


def stress_page(inputs, baseline, history):
    st.header("Integrated Stress Analysis")
    st.caption("Prospective illustration · last verified historical target applied hypothetically · no real capital")
    st.write("Current corporate values reprice Apple from the verified September 24 close. The monitor applies "
             "the shock to direct Apple common-stock exposure through each ETF. The portfolio and benchmark "
             "both use $100,000 for comparability.")
    mode = st.radio("Stress evidence mode", ("Frozen research", "Current monitoring"), horizontal=True)
    frozen = mode == "Frozen research"
    if frozen:
        as_of = st.date_input("Frozen monitoring demonstration date", value=REVIEW_DATE, max_value=date.today())
        if as_of != REVIEW_DATE:
            raise ValueError(f"Frozen research requires the documented monitoring demonstration date {REVIEW_DATE}.")
        st.caption("Replays the September 24 investment analysis and November 26 monitoring demonstration. "
                   "Only disclosures available on September 24 enter the AI prompt.")
        inputs = notebook_inputs()
    else:
        as_of = date.today()
        st.caption(f"Current monitoring uses today's date ({as_of}) for holdings freshness and disclosure cutoff. "
                   "The September 24 price remains the reference for the hypothetical shock.")
    review = review_panel(VALUATION_DATE if frozen else as_of, mode)
    required = scenario_selection(review)
    holdings = reviewed_snapshot("holdings.json")
    st.caption(f"Equity holdings dated September 30, 2026 · {MAX_HOLDINGS_AGE}-day freshness rule. "
               "BND, VB and BIL use disclosed mandate-based zero common-equity exposure.")
    cases = valuation_cases(inputs)
    edited = any(cases[name]["per_share"] != baseline[name]["per_share"] for name in cases)
    st.caption("Valuation input: " + ("interactive operating assumptions" if edited else "frozen operating assumptions"))
    validate_current_cases(cases)
    reports = prospective_report(cases, inputs.market_price, history, holdings, as_of)
    target = history["decisions"][-1]
    st.caption(f"Target allocation carried forward from {target['date']}; historical returns are reported separately.")
    st.dataframe(pd.DataFrame([
        {"Scenario": LABELS[name], "Decision use": "Required" if name in required else "Exploratory",
         "DCF / share": f"${row['scenario_value_usd']:.2f}",
         "Apple shock": pct(row["apple_repricing_fraction"]),
         "Pilot Apple weight": pct(row["portfolio"]["aapl_weight"]),
         "Pilot effect": pct(row["portfolio"]["stress_fraction"]),
         "Pilot USD": f"{row['portfolio']['stress_usd']:+,.2f}",
         "Benchmark Apple weight": pct(row["benchmark"]["aapl_weight"]),
         "Benchmark effect": pct(row["benchmark"]["stress_fraction"]),
         "Benchmark USD": f"{row['benchmark']['stress_usd']:+,.2f}"}
        for name, row in reports.items()
    ]), hide_index=True, width="stretch")
    st.subheader("Draft committee escalation")
    st.caption("Student-approved experimental defaults. Edits are exploratory. A trigger requests discussion only.")
    left, right = st.columns(2)
    loss = left.number_input("Portfolio loss limit (%)", min_value=.01, max_value=100.0,
                             value=DRAFT_LOSS_LIMIT_PCT, step=.01)
    relative = right.number_input("Loss versus benchmark limit (percentage points)", min_value=.01,
                                  max_value=100.0, value=DRAFT_RELATIVE_LIMIT_PP, step=.01)
    st.caption("Policy evaluates required scenarios: " + ", ".join(LABELS[name] for name in required) + ".")
    triggers = escalation({LABELS[name]: reports[name] for name in required}, loss, relative)
    if not review or not review["approved"]:
        st.caption("Disclosure review is incomplete or rejected. Clearance withheld; mandatory scenarios remain visible.")
    else:
        st.caption("Disclosure review is complete. The result is still a draft committee assessment.")
    if triggers:
        st.warning("Draft outcome: escalate to committee review")
        for reason in triggers:
            st.write(reason)
    else:
        st.info("Draft outcome: thresholds not met in the displayed scenarios.")
    st.caption("Approval, allocation and trading authority remain with the committee. "
               "Apple credit and cross-asset spillovers are outside the common-equity stress.")


def provenance(checks, evidence):
    st.header("Validation and Provenance")
    st.markdown(f"""
- **Apple notebook.** October 19, 2026; SHA-256 `{evidence['notebook_sha256']}`.
  [FY2025 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm)
  and [June 2026 10-Q](https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm).
- **Reference quote.** September 24 regular-session close, USD 335.92, checked against
  [Apple investor relations]({PRICE_SOURCE}) and the [historical close column]({PRICE_CROSS_CHECK}).
  The dividend-adjusted close is a different series.
- **Portfolio.** [Project 2 frozen revision](https://github.com/eliriley0-collab/Project-2-MGMT-439/commit/f6169faa95169eb6c4a192cc51b331c107ea732d).
  Public saved evidence is bundled. Exact historical replay requires the locally authorized snapshot.
""")
    try:
        holdings = reviewed_snapshot("holdings.json")
        for ticker, row in holdings.items():
            st.markdown(f"- **{ticker}** · {pct(row['weight'])} · {row['basis']} · "
                        f"dated {row['as_of'] or 'mandate assumption'} · [source]({row['source']})")
    except ERRORS as exc:
        st.warning(str(exc))
    st.caption(f"Reference and holdings evidence reviewed on {REVIEW_DATE}. "
               "Indicative factsheet weights are rounded. Zero exposures are modeled from fund mandates.")
    with st.expander("54 migrated Apple checks"):
        st.dataframe(pd.DataFrame(checks, columns=["Check", "Passed"]), hide_index=True, width="stretch")
    st.write("Five filing-anchor assertions, eight scenario or input-behavior checks, and 41 internal assertions. "
             "The quote check leaves the diluted-share proxy, capital costs and peer inputs unresolved.")
    st.code("streamlit run capstone_app.py\npython verify_apple.py\npython verify_published.py\n"
            "python verify.py\npython verify_stress.py\npython verify_committee.py\npython verify_ai.py", language="bash")
    with st.expander("Captured regression and smoke test output"):
        for filename in ("etf-published-checks.txt", "etf-clean-tests.txt",
                         "etf-local-tests.txt", "stress-checks.txt", "committee-checks.txt", "ai-checks.txt"):
            path = ROOT / "evidence" / filename
            st.write(filename)
            if path.is_file():
                st.code(path.read_text())
            else:
                st.caption("Execution log unavailable.")
    st.caption("See README.md for setup and input limitations.")


section = st.sidebar.radio("Committee sections", SECTIONS)
try:
    inputs = notebook_inputs()
    evidence = reviewed_snapshot("apple_baseline.json")
    baseline, checks = apple_baseline(inputs, evidence)
    inputs.assumptions.update(st.session_state.get("operating_values", {}))
    if section == SECTIONS[0]:
        overview(baseline, reviewed_snapshot("visible-output.json"))
    elif section == SECTIONS[1]:
        corporate(inputs, baseline, checks)
    elif section == SECTIONS[2]:
        st.header("Portfolio Analysis")
        mode = st.radio("Evidence mode", ["Saved historical results", "Synthetic optimizer demo"], horizontal=True)
        if mode == "Saved historical results":
            history = reviewed_snapshot("visible-output.json")
            st.caption("Historical evidence · cutoff September 30, 2026 · benchmark 60% SPY / 40% BND")
            portfolio_results(history)
            locked = reviewed_snapshot("locked-reserve-90-output.json")
            with st.expander("Prior Project 2 infeasibility evidence"):
                st.write(f"Saved 90% BIL case: best eligible return {pct(locked['decisions'][0]['best_net_within_risk'])}.")
                st.dataframe(pd.DataFrame([
                    {"Date": row["date"], "Status": row["portfolios"][NAMES[2]]["status"]}
                    for row in locked["decisions"]
                ]), hide_index=True, width="stretch")
        else:
            st.warning("Synthetic demonstration. Generated prices are separate from historical and stress results.")
            portfolio_results(evaluate(*demo_data(), Settings()))
    elif section == SECTIONS[3]:
        stress_page(inputs, baseline, reviewed_snapshot("visible-output.json"))
    else:
        provenance(checks, evidence)
except ERRORS as exc:
    st.error(f"Analysis withheld: {exc}")
