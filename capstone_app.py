"""Integrated investment committee foundation. Run with streamlit run capstone_app.py."""
from math import isfinite

import altair as alt
import pandas as pd
import streamlit as st

from aegis_ui import (FROZEN, LABELS, brand, command_center, evidence_dates, intelligence, navigation, risk_lab)
from ai_panel import selected_review
from apple import peer_valuation, reverse_dcf, sensitivity_grid, valuation_cases
from apple_inputs import notebook_inputs, notebook_peer_inputs
from committee import (PRICE_CROSS_CHECK, PRICE_SOURCE, REVIEW_DATE, ROOT, reviewed_snapshot)
from engine import INITIAL_VALUE, NAMES, Settings, demo_data, evaluate, performance
from verify_apple import baseline_checks

st.set_page_config(page_title="AEGIS | Investment Intelligence", layout="wide")
brand()

SECTIONS = ("Overview", "Research", "Portfolio", "Intelligence", "Validation")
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
        values = (growth * INITIAL_VALUE).rename_axis("Date").reset_index()
        values["Date"] = pd.to_datetime(values["Date"])
        values = values.melt(id_vars="Date", var_name="Strategy", value_name="Value")
        chart = alt.Chart(values).mark_line(strokeWidth=2).encode(
            x=alt.X("Date:T", axis=alt.Axis(tickCount=5)),
            y=alt.Y("Value:Q", title="Simulated value", scale=alt.Scale(zero=False),
                    axis=alt.Axis(format="$,.2f", tickCount=5)),
            color=alt.Color("Strategy:N", scale=alt.Scale(range=["#293f50", "#798991", "#556e66", "#ad8f71"]),
                            legend=alt.Legend(orient="bottom", title=None)),
            tooltip=[alt.Tooltip("Date:T", format="%b %d, %Y"), "Strategy:N",
                     alt.Tooltip("Value:Q", format="$,.2f")],
        )
        st.altair_chart(chart.properties(height=300), use_container_width=True)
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


def corporate(inputs, baseline, checks):
    st.title("Apple valuation")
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
    st.metric("Long-term growth implied by the share price", "No solution in model range" if implied is None else pct(implied))
    st.caption("Reverse DCF holds the current explicit forecast and terminal ROIC fixed.")
    st.subheader("How discount rates and long-term growth affect value")
    st.dataframe(grid.style.format("${:.2f}"), width="stretch")
    st.caption("Rows show the weighted average cost of capital (WACC). Columns show terminal growth.")
    peer = peer_valuation(*notebook_peer_inputs())
    st.caption(f"Qualified single-peer references: Meta EV/EBIT ${peer['ev_ebit_per_share']:.2f} "
               f"and P/E ${peer['pe_per_share']:.2f} per Apple share.")
    st.success(f"{len(checks)}/54 checks passed on the frozen Apple baseline.")
    st.caption("Interactive results are exploratory. Stress monitoring validates the current cases separately.")


def store_operating(key):
    st.session_state.setdefault("operating_values", {})[key] = round(
        st.session_state[f"operating_{key}"] / 100, 6)


def provenance(checks, evidence):
    st.title("Validation")
    st.caption("Model checks, source records and how to reproduce results")
    cards = st.columns(3)
    cards[0].metric("Apple baseline checks", f"{sum(passed for _, passed in checks)}/{len(checks)}")
    cards[1].metric("Notebook evidence", "Verified")
    cards[2].metric("ETF replay", "Saved evidence")
    with st.expander("Source records and holdings", expanded=True):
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


section = navigation("mainnav", SECTIONS)
research_view = navigation("researchnav", ("Apple valuation", "Reverse stress")) if section == "Research" else None
monitor_mode = st.session_state.setdefault("selected_evidence", FROZEN)
if section in ("Overview", "Intelligence") or research_view == "Reverse stress":
    monitor_mode = st.selectbox("Evidence mode", (FROZEN, "Current monitoring"),
                                index=(FROZEN, "Current monitoring").index(monitor_mode), key="monitor_mode",
                                width=245, help="Current monitoring checks holdings against today's date.")
    st.session_state.selected_evidence = monitor_mode
for key in list(st.session_state):
    if key.startswith("lab_"):
        st.session_state[key] = st.session_state[key]
try:
    inputs = notebook_inputs()
    evidence = reviewed_snapshot("apple_baseline.json")
    baseline, checks = apple_baseline(inputs, evidence)
    inputs.assumptions.update(st.session_state.get("operating_values", {}))
    if section in ("Overview", "Intelligence") or research_view == "Reverse stress":
        history = reviewed_snapshot("visible-output.json")
        holdings = reviewed_snapshot("holdings.json")
        model = notebook_inputs() if monitor_mode == FROZEN else inputs
        cases = baseline if monitor_mode == FROZEN else valuation_cases(model)
        validate_current_cases(cases)
        _, cutoff = evidence_dates(monitor_mode)
        if section == "Intelligence":
            intelligence(monitor_mode, cases, history, holdings)
        else:
            review = selected_review(cutoff, monitor_mode)
            if section == "Overview":
                command_center(monitor_mode, model, cases, history, holdings, review)
            else:
                risk_lab(monitor_mode, inputs, history, holdings, review, validate_current_cases)
    elif research_view == "Apple valuation":
        corporate(inputs, baseline, checks)
    elif section == "Portfolio":
        st.title("Portfolio performance")
        mode = st.selectbox("Portfolio dataset", ["Saved historical results", "Synthetic optimizer demo"], width=325)
        if mode == "Saved historical results":
            history = reviewed_snapshot("visible-output.json")
            st.caption("Historical evidence · cutoff September 30, 2026 · benchmark 60% SPY / 40% BND")
            with st.expander("Mandate constraints"):
                st.caption("Long-only mandate · 5% estimated annual net return target · 5% minimum BIL · "
                           "10 bp trading cost setting · benchmark volatility cap · no allocation on infeasibility.")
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
    else:
        provenance(checks, evidence)
except ERRORS as exc:
    st.error(f"Analysis withheld: {exc}")
