"""Presentation for the AEGIS command center, scenario lab and disclosure workflow."""
from copy import deepcopy
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from aegis_report import committee_report
from aegis_risk import reverse_stress, scenario_reports
from ai_evidence import evidence_at
from ai_panel import DRIVERS, RISKS, review_panel
from ai_review import scenario_selection
from apple import valuation_cases
from apple_inputs import notebook_inputs
from committee import (DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP, MAX_HOLDINGS_AGE,
                       REFERENCE_PRICE, REVIEW_DATE, VALUATION_DATE, escalation)
from engine import INITIAL_VALUE, NAMES

LABELS = {"downside": "Downside", "base": "Base", "upside": "Upside",
          "higher_ai_cost": "Higher AI cost"}
FROZEN = "Frozen research"


def brand():
    st.markdown("""
<style>
:root {font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;}
.stApp, .stApp button, .stApp input, .stApp textarea, .stApp h1, .stApp h2, .stApp h3, .stApp p {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
[data-testid="stMainBlockContainer"] {padding-top: 4.3rem; max-width: 76rem;}
[data-testid="stHeader"] {background: #f6f6f3;}
[data-testid="stAppDeployButton"] {display:none;}
.stApp h1 {font-weight: 670; letter-spacing: -.055em; line-height: 1.12;}
.stApp h2, .stApp h3 {font-weight: 630; letter-spacing: -.035em;}
.aegis-brand {display:flex; gap:.8rem; align-items:baseline; padding-bottom:.1rem;}
.aegis-name {font-size:1.35rem;font-weight:750;letter-spacing:.13em;color:#212428;}
.aegis-sub {font-size:.78rem;color:#5b6063;}
[data-testid="stMetric"] {background:#fff;border:1px solid #e1e3df;border-radius:1rem;padding:1rem 1.12rem;}
[data-testid="stMetricValue"] {font-size:clamp(1.1rem, 2.6vw, 1.85rem);letter-spacing:-.035em;font-variant-numeric:tabular-nums;}
[data-testid="stMetricValue"] > div, [data-testid="stMetricLabel"] p {white-space:normal;overflow-wrap:anywhere;}
[data-testid="stVerticalBlockBorderWrapper"], .st-key-risk_summary, .st-key-valuation_summary,
[class*="st-key-insight_"] {background:#fff;border-radius:1rem;}
.stButton button, .stDownloadButton button {border-radius:.7rem;font-weight:600;}
html [class~="st-key-mainnav"] {padding-bottom:.9rem;border-bottom:1px solid #e1e3df;}
html [class~="st-key-mainnav"] [data-testid="stHorizontalBlock"] {gap:.35rem;}
html [class~="st-key-mainnav"] button {min-height:2.35rem;padding:.3rem .42rem;}
html [class~="st-key-mainnav"] button[kind="secondary"] {background:transparent;border-color:transparent;}
html [class~="st-key-mainnav"] button[kind="primary"] {background:#e7eae7;color:#212428;border-color:transparent;}
.budget-track {height:.65rem;border-radius:.35rem;background:#edece8;position:relative;margin:.7rem 0 .55rem;}
.budget-track span {position:absolute;top:0;height:100%;}
.budget-track .within {background:#658276;left:0;border-radius:.35rem 0 0 .35rem;}
.budget-track .excess {background:#b46a37;border-radius:0 .35rem .35rem 0;}
.budget-track .limit {top:-.2rem;height:1.05rem;width:2px;background:#292d30;transform:translateX(-50%);}
.budget-legend {display:flex;justify-content:space-between;gap:.3rem .9rem;flex-wrap:wrap;
    color:#565d60;font-size:.85rem;font-variant-numeric:tabular-nums;}
.budget-legend .over {color:#8c4b26;font-weight:650;}
@media (max-width: 640px) {
    [data-testid="stMainBlockContainer"] {padding-top:3.6rem;}
    html [class~="st-key-mainnav"] [data-testid="stHorizontalBlock"] {display:flex;flex-wrap:wrap;}
    html [class~="st-key-mainnav"] [data-testid="stColumn"] {width:auto!important;flex:1 0 29%!important;}
}
</style>
<div class="aegis-brand"><span class="aegis-name">AEGIS</span><span class="aegis-sub">Investment Intelligence</span></div>
""", unsafe_allow_html=True)


def navigation(key, options):
    def choose(value):
        st.session_state[key] = value

    active = st.session_state.setdefault(key, options[0])
    with st.container(key=key):
        for option, column in zip(options, st.columns(len(options))):
            column.button(option, key=f"{key}:{option}", type="primary" if option == active else "secondary",
                          width="stretch", on_click=choose, args=(option,))
    return active


def valuation_range(cases):
    names = ("downside", "base", "upside")
    points = [{"Case": LABELS[name], "Value": cases[name]["per_share"]} for name in names]
    frame = pd.DataFrame(points).sort_values("Value", kind="stable")
    low, high = frame["Value"].iloc[[0, -1]]
    padding = max((high - low) * .12, 1)
    chart = alt.Chart(frame).encode(
        x=alt.X("Value:Q", title="USD per Apple share",
                scale=alt.Scale(domain=[max(0, low - padding), high + padding], nice=False, zero=False),
                axis=alt.Axis(format="$,.2f", grid=False, tickCount=5)),
        y=alt.value(34),
        tooltip=["Case", alt.Tooltip("Value:Q", format="$,.2f")],
    )
    st.altair_chart((chart.mark_line(color="#aab3b7", strokeWidth=2) +
                     chart.mark_circle(color="#344f62", size=100)).properties(height=72).configure_view(stroke=None),
                    use_container_width=True)
    columns = st.columns(3)
    for column, point in zip(columns, points):
        column.caption(f"{point['Case']} · ${point['Value']:.2f}")


def budget_bar(budget, limit):
    scale = max(limit * 1.15, budget.loss_usd * 1.03)
    threshold = 100 * limit / scale
    within = 100 * min(budget.loss_usd, limit) / scale
    excess = max(0, budget.loss_usd - limit)
    status = f"${excess:,.2f} over limit" if excess else f"${budget.remaining_usd:,.2f} remaining"
    status_class = "over" if excess else ""
    st.markdown(
        f'<div class="budget-track" role="img" aria-label="Modeled loss ${budget.loss_usd:,.2f}. '
        f'Loss limit ${limit:,.2f}. {status}.">'
        f'<span class="within" style="width:{within:.4f}%"></span>'
        f'<span class="excess" style="left:{threshold:.4f}%;width:{100 * excess / scale:.4f}%"></span>'
        f'<span class="limit" style="left:{threshold:.4f}%" title="Loss limit ${limit:,.2f}"></span></div>'
        f'<div class="budget-legend"><span>${budget.loss_usd:,.2f} modeled loss</span>'
        f'<span>${limit:,.2f} limit</span><span class="{status_class}">{status}</span></div>',
        unsafe_allow_html=True,
    )


def insight_cards(review, cutoff, cases, reports):
    if not review or not review["approved"]:
        approval_status(review)
        return
    st.caption(f"Human review · {review['disposition']} · {review['reviewer']}")
    st.caption("Purdue GenAI interpreted the filings. AEGIS calculated the hypothetical effects using its financial models.")
    findings = review["approved"]["risks"]
    sources = evidence_at(cutoff)
    required = scenario_selection(review)
    for column, finding in zip(st.columns(len(findings)), findings):
        name = finding["scenario_id"]
        source = sources[finding["source_id"]]
        price = cases[name]["per_share"]
        delta = price - cases["base"]["per_share"]
        with column, st.container(border=True, key=f"insight_{finding['risk_id']}"):
            st.markdown(f"**{RISKS[finding['risk_id']]}**")
            st.caption("Affected drivers · " + ", ".join(DRIVERS[key] for key in finding["affected_drivers"]))
            st.markdown(f"**Modeled Apple value** · {price:,.2f} USD/share ({delta:+,.2f} vs. Base)")
            if name in reports:
                pilot = reports[name]["portfolio"]["stress_usd"]
                st.markdown(f"**Modeled pilot gain/loss** · {pilot:+,.2f} USD")
                hits = reasons(reports, (name,), DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP)
                action = ("Flag for committee review" if hits else "Keep checking against the loss limits")
            else:
                st.markdown("**Modeled pilot gain/loss** · Withheld")
                action = "Refresh and review holdings before evaluating the loss limits"
            if name in required:
                status = "added after review" if name not in scenario_selection(None) else "already required"
                st.write(f"**Monitoring action** · {action}. {LABELS[name]} is {status}.")
            with st.expander("Filing evidence and model limits"):
                st.markdown(f"**Verified filing excerpt** · {source['filed']} · [{source['section']}]({source['url']})")
                st.write(finding["evidence_quote"])
                st.write(f"**AI interpretation** · {finding['mechanism']}")
                st.caption(finding["uncertainty"])
                st.caption("The model compares the full scenario with Base. Other assumptions may contribute to the difference.")
                st.caption(f"Reviewed {review['reviewed_at']} · {review['reviewer']}.")


def download_decision(mode, model, cases, history, holdings, review, reports, required, triggers,
                      loss, relative, selected, budget, *, voo=None, blocked=None):
    as_of, cutoff = evidence_dates(mode)
    target = history["decisions"][-1]
    weights = target["portfolios"][NAMES[2]]["weights"]
    if voo is not None:
        weights = dict.fromkeys(weights, 0.0)
        weights.update(VOO=voo, BIL=1 - voo)
    report = committee_report(
        mode=mode, as_of=as_of, cutoff=cutoff, model=model, cases=cases, target=target,
        holdings=holdings, review=review, reports=reports, required=required, triggers=triggers,
        loss=loss, relative=relative, selected=selected, budget=budget, weights=weights,
        hypothetical=voo is not None, blocked=blocked,
    )
    st.download_button("Download committee report", report, "aegis-committee-report.md",
                       "text/markdown", on_click="ignore")


def evidence_dates(mode):
    if mode == FROZEN:
        return REVIEW_DATE, VALUATION_DATE
    today = date.today()
    return today, today


def evidence_status(mode, holdings):
    as_of, cutoff = evidence_dates(mode)
    dated = sorted({row["as_of"] for row in holdings.values() if row["as_of"]})
    ages = [(as_of - date.fromisoformat(day)).days for day in dated]
    usable = (bool(ages) and all(0 <= age <= MAX_HOLDINGS_AGE for age in ages)
              and all(date.fromisoformat(row["observed_on"]) <= as_of for row in holdings.values()))
    st.caption(f"{mode} · monitoring date {as_of} · disclosure cutoff {cutoff} · "
               f"September 24 historical price anchor ${REFERENCE_PRICE:.2f}")
    st.caption(f"Dated equity holdings {', '.join(dated)} · oldest age {max(ages, default=0)} days · "
               f"{MAX_HOLDINGS_AGE}-day maximum · {'within window' if usable else 'outside evidence window'}")


def allocation_caption(history):
    target = history["decisions"][-1]
    weights = target["portfolios"][NAMES[2]]["weights"]
    mix = " / ".join(f"{weight:.0%} {ticker}" for ticker, weight in weights.items() if weight)
    st.caption(f"Historical optimizer target {mix} · passed mandate checks on {target['date']}. "
               "Carrying that mix forward is hypothetical. Benchmark 60% SPY / 40% BND.")


def required_labels(required):
    return ", ".join(LABELS[name] for name in required)


def reasons(reports, required, loss, relative):
    return escalation({LABELS[name]: reports[name] for name in required}, loss, relative)


def outcome(triggers):
    return "Escalate" if triggers else "No trigger"


def approval_status(review):
    if not review or not review["approved"]:
        st.caption("Human disclosure approval pending or rejected · monitoring clearance withheld.")
    else:
        st.caption(f"Human disclosure review · {review['disposition']} · {review['reviewer']}. "
                   "Committee authorization remains pending.")


def command_center(mode, model, cases, history, holdings, review):
    st.title("Portfolio overview")
    as_of, cutoff = evidence_dates(mode)
    st.caption(f"{mode} · {as_of:%B %d, %Y} · Paper pilot")
    required = scenario_selection(review)
    loss, relative = DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP
    blocked = None
    reports = {}
    try:
        reports = scenario_reports(cases, REFERENCE_PRICE, history, holdings, as_of)
    except ValueError as exc:
        blocked = str(exc)

    triggers = reasons(reports, required, loss, relative) if reports else []
    downside = reports.get("downside")
    worst = min(required, key=lambda name: reports[name]["portfolio"]["stress_usd"]) if reports else "downside"
    budget = reverse_stress(reports[worst], loss) if reports else None
    headline = st.columns(4)
    headline[0].metric("Simulated portfolio", f"${INITIAL_VALUE:,.2f}")
    headline[0].caption("Paper pilot capital")
    headline[1].metric("Committee review", "Withheld" if blocked else outcome(triggers))
    headline[2].metric("Apple exposure", f"{downside['portfolio']['aapl_weight']:.3%}" if downside else "Withheld")
    if downside:
        headline[2].caption(f"${INITIAL_VALUE * downside['portfolio']['aapl_weight']:,.2f} look-through exposure")
    headline[3].metric("Downside loss", f"${max(0, -downside['portfolio']['stress_usd']):,.2f}" if downside else "Withheld")
    if blocked:
        st.warning(f"Current stress results withheld. {blocked} Choose Frozen research for the reviewed replay.")
    elif triggers:
        st.warning(" ".join(triggers))
    else:
        st.info("All required cases are within the selected policy thresholds.")

    risk, valuation = st.columns(2)
    with risk, st.container(border=True, key="risk_summary"):
        st.subheader("Loss budget")
        if budget:
            st.markdown(f"**{budget.utilization:.1%}** utilized")
            budget_bar(budget, INITIAL_VALUE * loss / 100)
            critical = "Unreachable" if budget.breach_price is None else f"${budget.breach_price:,.2f}"
            st.write(f"**{critical}** · Apple share price that triggers review")
        else:
            st.write("Awaiting reviewed holdings.")
            st.caption(f"Policy threshold ${INITIAL_VALUE * loss / 100:,.2f} · {loss:.2f}% of simulated capital")
    with valuation, st.container(border=True, key="valuation_summary"):
        st.subheader("Apple valuation range")
        st.caption("September 2026 research inputs · modeled values")
        valuation_range(cases)

    st.subheader("Risk insights")
    insight_cards(review, cutoff, cases, reports)
    with st.expander("Evidence and method"):
        evidence_status(mode, holdings)
        allocation_caption(history)
        st.caption(f"Required cases · {required_labels(required)}. Budget use reflects the largest required loss.")
    download_decision(mode, model, cases, history, holdings, review, reports, required, triggers,
                      loss, relative, worst, budget, blocked=blocked)


def risk_lab(mode, inputs, history, holdings, review, validate_cases):
    st.title("Reverse stress")
    with st.expander("Evidence and allocation details"):
        evidence_status(mode, holdings)
        allocation_caption(history)
    as_of, _ = evidence_dates(mode)
    original = notebook_inputs()
    before_cases = valuation_cases(original)
    # Gate the lab before showing any current stress result.
    try:
        before = scenario_reports(before_cases, original.market_price, history, holdings, as_of)
    except ValueError as exc:
        st.error(f"Analysis withheld: {exc}")
        return
    model = deepcopy(original if mode == FROZEN else inputs)
    st.caption("Explore how a margin or allocation change affects the monitored policy limits.")
    case_col, allocation_col = st.columns(2)
    with case_col:
        margin = st.slider("Products gross margin (%)", 20.0, 60.0,
                           round(model.assumptions["products_gross_margin"] * 100, 2), .1,
                           key=f"lab_margin:{mode}")
        model.assumptions["products_gross_margin"] = round(margin / 100, 6)
    with allocation_col:
        custom = st.checkbox("Explore a hypothetical VOO / BIL mix", key=f"lab_mix:{mode}")
        voo = st.slider("Hypothetical VOO weight (%)", 0, 95, 5, key=f"lab_voo:{mode}") / 100 if custom else None
        if custom:
            st.caption(f"{voo:.0%} VOO / {1 - voo:.0%} BIL · no optimizer or mandate approval for this mix.")
    with st.expander("Experimental policy limits"):
        left, right = st.columns(2)
        loss = left.number_input("Absolute loss limit (%)", .01, 100.0, DRAFT_LOSS_LIMIT_PCT, .01,
                                 key=f"lab_loss:{mode}")
        relative = right.number_input("Relative loss limit (percentage points)", .01, 100.0,
                                      DRAFT_RELATIVE_LIMIT_PP, .01, key=f"lab_relative:{mode}")
    cases = valuation_cases(model)
    validate_cases(cases)
    after = scenario_reports(cases, model.market_price, history, holdings, as_of, voo)
    required = scenario_selection(review)
    selected = st.selectbox("Scenario to inspect", list(LABELS), index=1, format_func=LABELS.get,
                            key=f"lab_case:{mode}", width=285)
    row = after[selected]
    budget = reverse_stress(row, loss)
    limit = row["capital_usd"] * loss / 100
    cards = st.columns(3)
    cards[0].metric("Apple price that triggers review", "Unreachable" if budget.breach_price is None
                    else f"${budget.breach_price:,.2f}")
    cards[0].caption("Triggers at or below this valuation · USD per share")
    cards[1].metric("Loss budget remaining", f"${budget.remaining_usd:,.2f}")
    cards[1].caption(f"Against ${limit:,.2f} absolute budget · negative means over budget")
    cards[2].metric("Loss budget used", f"{budget.utilization:.1%}")
    cards[2].caption(f"{LABELS[selected]} · {'required' if selected in required else 'exploratory'}")
    budget_bar(budget, limit)
    with st.expander("Calculation and ETF exposure"):
        st.latex(r"V_{\mathrm{trigger}}=P_{\mathrm{reference}}\left(1-\frac{L}{w_{\mathrm{Apple}}}\right)")
        st.write("L is the absolute loss limit as a fraction of capital. The trigger is unreachable "
                 "when a complete Apple write-down would lose less than the limit.")
        st.dataframe(pd.DataFrame([{"ETF": ticker, "Apple common stock": f"{weight:.2%}"}
                                  for ticker, weight in row["etf_aapl_weights"].items()]),
                     hide_index=True, width="stretch")
    st.subheader("How the scenario affects the pilot")
    previous = before[selected]
    st.caption("Products margin → Apple valuation → ETF exposure → Pilot gain or loss → Committee review")
    flow = st.columns(5)
    old_year = before_cases[selected]["forecast"].iloc[0]
    new_year = cases[selected]["forecast"].iloc[0]
    old_margin = 1 - old_year["product_cogs"] / old_year["products"]
    new_margin = 1 - new_year["product_cogs"] / new_year["products"]
    flow[0].metric("Products margin", f"{new_margin:.1%}",
                   f"{(new_margin - old_margin) * 100:+.1f} pp", delta_color="off")
    flow[1].metric("Apple valuation", f"${row['scenario_value_usd']:.2f}",
                   f"{row['scenario_value_usd'] - previous['scenario_value_usd']:+.2f} USD", delta_color="off")
    flow[2].metric("Pilot Apple weight", f"{row['portfolio']['aapl_weight']:.3%}",
                   f"{(row['portfolio']['aapl_weight'] - previous['portfolio']['aapl_weight']) * 100:+.3f} pp",
                   delta_color="off")
    flow[3].metric("Pilot P&L", f"{row['portfolio']['stress_usd']:,.2f} USD",
                   f"{row['portfolio']['stress_usd'] - previous['portfolio']['stress_usd']:+,.2f} USD",
                   delta_color="off")
    old_triggers = reasons(before, required, loss, relative)
    new_triggers = reasons(after, required, loss, relative)
    flow[4].metric("Committee review", outcome(new_triggers))
    st.caption("Downside and Upside retain their original segment overrides. Higher AI cost retains its R&D "
               "and capex overrides. The policy signal considers all required cases.")
    records = []
    for name in LABELS:
        for stage, report in (("Baseline", before[name]), ("Scenario", after[name])):
            records.append({"Case": LABELS[name], "View": stage, "Decision use": "Required" if name in required else "Exploratory",
                            "DCF / share": report["scenario_value_usd"], "Apple repricing": report["apple_repricing_fraction"],
                            "Pilot P&L": report["portfolio"]["stress_usd"], "Benchmark P&L": report["benchmark"]["stress_usd"],
                            "Relative P&L (pp)": 100 * (report["portfolio"]["stress_fraction"] -
                                                       report["benchmark"]["stress_fraction"])})
    frame = pd.DataFrame(records)
    series = ["Pilot P&L", "Benchmark P&L"]
    comparison = frame.loc[frame["Case"] == LABELS[selected], ["View", *series]].melt(
        id_vars="View", var_name="Portfolio", value_name="Gain or loss"
    )
    chart = alt.Chart(comparison).mark_bar().encode(
        x=alt.X("View:N", title=None, sort=["Baseline", "Scenario"], axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Portfolio:N", sort=series),
        y=alt.Y("Gain or loss:Q", axis=alt.Axis(format="$,.2f", tickCount=5)),
        color=alt.Color("Portfolio:N", scale=alt.Scale(domain=series, range=["#344f62", "#8a9996"]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["View:N", "Portfolio:N", alt.Tooltip("Gain or loss:Q", format="$,.2f")],
    )
    st.altair_chart(chart.properties(height=235), use_container_width=True)
    st.dataframe(frame, hide_index=True, width="stretch", column_config={
        "DCF / share": st.column_config.NumberColumn(format="dollar"),
        "Apple repricing": st.column_config.NumberColumn(format="percent"),
        "Pilot P&L": st.column_config.NumberColumn(format="dollar"),
        "Benchmark P&L": st.column_config.NumberColumn(format="dollar"),
        "Relative P&L (pp)": st.column_config.NumberColumn(format="%.3f"),
    })
    st.write(f"Baseline **{outcome(old_triggers)}** → Scenario **{outcome(new_triggers)}**")
    st.caption(f"Both use the same limits and required cases · {required_labels(required)}.")
    if old_triggers == new_triggers:
        st.write("The same policy tests determine both outcomes." if new_triggers
                 else "All required cases stay within both limits.")
    elif bool(old_triggers) == bool(new_triggers):
        st.write("The cases or limits driving escalation changed. At least one required case still breaches policy.")
    else:
        st.write("The selected assumptions moved the required cases across a policy limit.")
    with st.expander("Decision rationale"):
        st.write("Baseline triggers · " + (" ".join(old_triggers) or "None."))
        st.write("Scenario triggers · " + (" ".join(new_triggers) or "None."))
    download_decision(mode, model, cases, history, holdings, review, after, required, new_triggers,
                      loss, relative, selected, budget, voo=voo)
    approval_status(review)


def intelligence(mode, cases, history, holdings):
    st.title("Disclosure intelligence")
    evidence_status(mode, holdings)
    as_of, cutoff = evidence_dates(mode)
    review = review_panel(cutoff, mode)
    before, after = scenario_selection(None), scenario_selection(review)
    st.subheader("Monitoring impact")
    st.write(f"Before approval **{required_labels(before)}** → With selected review **{required_labels(after)}**")
    extra = [name for name in after if name not in before]
    if extra:
        st.info(f"Human approval added {required_labels(extra)} to the committee threshold checks.")
    st.caption("Approved findings may require an existing scenario. Financial assumptions come from the "
               "deterministic model. The committee controls investment authorization.")
    try:
        reports = scenario_reports(cases, REFERENCE_PRICE, history, holdings, as_of)
    except ValueError as exc:
        insight_cards(review, cutoff, cases, {})
        st.warning(f"Decision impact withheld. {exc}")
        return
    insight_cards(review, cutoff, cases, reports)
    for name in extra:
        st.write(f"{LABELS[name]} · pilot P&L {reports[name]['portfolio']['stress_usd']:+,.2f} USD · "
                 f"benchmark P&L {reports[name]['benchmark']['stress_usd']:+,.2f} USD")
    for label, required in (("Before approval", before), ("With selected review", after)):
        triggers = reasons(reports, required, DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP)
        st.write(f"**{label} · {outcome(triggers)}** " + " ".join(triggers))
