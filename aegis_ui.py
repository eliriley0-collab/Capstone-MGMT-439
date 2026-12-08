"""Presentation for the AEGIS command center, scenario lab and disclosure workflow."""
from copy import deepcopy
from datetime import date

import pandas as pd
import streamlit as st

from aegis_risk import reverse_stress, scenario_reports
from ai_panel import review_panel
from ai_review import scenario_selection
from apple import valuation_cases
from apple_inputs import notebook_inputs
from committee import (DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP, MAX_HOLDINGS_AGE,
                       REFERENCE_PRICE, REVIEW_DATE, VALUATION_DATE, escalation, reviewed_snapshot)
from engine import NAMES

LABELS = {"downside": "Downside", "base": "Base", "upside": "Upside",
          "higher_ai_cost": "Higher AI cost"}
FROZEN = "Frozen research"


def brand():
    st.markdown("""
<style>
[data-testid="stMainBlockContainer"] {padding-top: 4.5rem; max-width: 80rem;}
[data-testid="stSidebar"] {border-right: 1px solid #91a4ba55;}
.aegis-name {font-size: 2.65rem; line-height: 1.1; font-weight: 750; letter-spacing: .12em;}
.aegis-sub {font-size: .95rem; letter-spacing: .08em; margin: .5rem 0 1.65rem;}
[data-testid="stMetric"] {border: 1px solid #91a4ba55; border-top: 3px solid #308785;
    border-radius: .45rem; padding: .85rem 1rem; height: 100%;}
[data-testid="stMetricValue"] {font-size: clamp(1.05rem, 2.1vw, 1.8rem);}
[data-testid="stMetricValue"] > div, [data-testid="stMetricLabel"] p {white-space: normal; overflow-wrap: anywhere;}
</style>
<div class="aegis-name">AEGIS</div><div class="aegis-sub">INVESTMENT INTELLIGENCE</div>
""", unsafe_allow_html=True)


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


def decision(triggers):
    if triggers:
        st.warning("Escalate for committee review")
        for trigger in triggers:
            st.write(trigger)
    else:
        st.info("No policy threshold met")


def approval_status(review):
    if not review or not review["approved"]:
        st.caption("Human disclosure approval pending or rejected · monitoring clearance withheld.")
    else:
        st.caption(f"Human disclosure review · {review['disposition']} · {review['reviewer']}. "
                   "Committee authorization remains pending.")


def command_center(mode, cases, history, holdings, review):
    st.header("Executive command center")
    evidence_status(mode, holdings)
    values = [cases[name]["per_share"] for name in ("downside", "base", "upside")]
    cards = st.columns(4)
    cards[0].metric("Apple DCF range", f"${min(values):.2f}–${max(values):.2f}")
    cards[0].caption("Modeled downside to upside · USD per share")
    allocation_caption(history)
    approval_status(review)
    as_of, _ = evidence_dates(mode)
    try:
        reports = scenario_reports(cases, REFERENCE_PRICE, history, holdings, as_of)
    except ValueError as exc:
        cards[1].metric("Pilot Apple exposure", "Withheld")
        cards[2].metric("Risk budget use", "Withheld")
        cards[3].metric("Draft recommendation", "Withheld")
        st.warning(f"Monitoring withheld. {exc}")
        st.caption("Frozen research replays the dated evidence. The DCF remains anchored to September research inputs.")
        return
    required = scenario_selection(review)
    worst = min(required, key=lambda name: reports[name]["portfolio"]["stress_usd"])
    budget = reverse_stress(reports[worst], DRAFT_LOSS_LIMIT_PCT)
    triggers = reasons(reports, required, DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP)
    cards[1].metric("Pilot Apple exposure", f"{reports[worst]['portfolio']['aapl_weight']:.3%}")
    cards[1].caption(f"Benchmark {reports[worst]['benchmark']['aapl_weight']:.3%}")
    cards[2].metric("Risk budget use", f"{budget.utilization:.1%}")
    cards[2].caption(f"{LABELS[worst]} · {budget.remaining_usd:+,.2f} USD capacity")
    cards[3].metric("Draft recommendation", outcome(triggers))
    cards[3].caption("Paper pilot escalation policy")
    st.caption(f"Required cases · {required_labels(required)}")
    decision(triggers)
    st.caption("The proposed pilot uses $100,000 of simulated capital. Direct Apple initiation was WATCH / DEFER "
               "in the historical Project 1 decision.")


def risk_lab(mode, inputs, history, holdings, review, validate_cases):
    st.header("Reverse stress & risk transmission")
    evidence_status(mode, holdings)
    allocation_caption(history)
    as_of, _ = evidence_dates(mode)
    original = notebook_inputs()
    before_cases = valuation_cases(original)
    # Gate the lab before showing any current stress result.
    before = scenario_reports(before_cases, original.market_price, history, holdings, as_of)
    model = deepcopy(original if mode == FROZEN else inputs)
    st.caption("Scenario lab · exploratory controls compared with frozen corporate assumptions. "
               "The original experiment record is preserved separately.")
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
    selected = st.selectbox("Scenario to inspect", list(LABELS), index=1, format_func=LABELS.get)
    row = after[selected]
    budget = reverse_stress(row, loss)
    limit = row["capital_usd"] * loss / 100
    cards = st.columns(3)
    cards[0].metric("Apple absolute-loss trigger", "Unreachable" if budget.breach_price is None
                    else f"${budget.breach_price:,.8f}")
    cards[0].caption("Triggers at or below this valuation · USD per share")
    cards[1].metric("Remaining risk capacity", f"${budget.remaining_usd:,.2f}")
    cards[1].caption(f"Against ${limit:,.2f} absolute budget · negative means over budget")
    cards[2].metric("Absolute budget utilization", f"{budget.utilization:.1%}")
    cards[2].caption(f"{LABELS[selected]} · {'required' if selected in required else 'exploratory'}")
    with st.expander("Calculation and ETF exposure"):
        st.latex(r"V_{\mathrm{trigger}}=P_{\mathrm{reference}}\left(1-\frac{L}{w_{\mathrm{Apple}}}\right)")
        st.write("L is the absolute loss limit as a fraction of capital. The trigger is unreachable "
                 "when a complete Apple write-down would lose less than the limit.")
        st.dataframe(pd.DataFrame([{"ETF": ticker, "Apple common stock": f"{weight:.2%}"}
                                  for ticker, weight in row["etf_aapl_weights"].items()]),
                     hide_index=True, width="stretch")
    st.subheader("Risk transmission")
    previous = before[selected]
    st.caption("Products margin → Apple DCF → ETF look-through exposure × Apple repricing → Pilot P&L → Policy signal")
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
    flow[4].metric("Policy signal", outcome(new_triggers))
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
    chart = frame[frame["Case"] == LABELS[selected]].set_index("View")[["Pilot P&L", "Benchmark P&L"]]
    st.bar_chart(chart, x_label="Model view", y_label="Signed P&L (USD)", stack=False,
                 color=["#247D7A", "#6782A7"])
    st.dataframe(frame, hide_index=True, width="stretch", column_config={
        "DCF / share": st.column_config.NumberColumn(format="dollar"),
        "Apple repricing": st.column_config.NumberColumn(format="percent"),
        "Pilot P&L": st.column_config.NumberColumn(format="dollar"),
        "Benchmark P&L": st.column_config.NumberColumn(format="dollar"),
        "Relative P&L (pp)": st.column_config.NumberColumn(format="%.3f"),
    })
    st.write(f"Baseline **{outcome(old_triggers)}** → Scenario **{outcome(new_triggers)}**")
    st.caption(f"Both use the same limits and required cases · {required_labels(required)}.")
    st.write("Baseline triggers · " + (" ".join(old_triggers) or "None."))
    st.write("Scenario triggers · " + (" ".join(new_triggers) or "None."))
    approval_status(review)


def intelligence(mode, cases, history, holdings):
    st.header("AI intelligence")
    evidence_status(mode, holdings)
    as_of, cutoff = evidence_dates(mode)
    review = review_panel(cutoff, mode)
    approval_status(review)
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
        st.warning(f"Decision impact withheld. {exc}")
        return
    for name in extra:
        st.write(f"{LABELS[name]} · pilot P&L {reports[name]['portfolio']['stress_usd']:+,.2f} USD · "
                 f"benchmark P&L {reports[name]['benchmark']['stress_usd']:+,.2f} USD")
    for label, required in (("Before approval", before), ("With selected review", after)):
        triggers = reasons(reports, required, DRAFT_LOSS_LIMIT_PCT, DRAFT_RELATIVE_LIMIT_PP)
        st.write(f"**{label} · {outcome(triggers)}** " + " ".join(triggers))
