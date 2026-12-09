"""Build a committee-facing record from the selected application run."""
from ai_evidence import evidence_at
from committee import MAX_HOLDINGS_AGE, REFERENCE_PRICE, REPORT_DATE, VALUATION_DATE
from engine import INITIAL_VALUE


def committee_report(*, mode, as_of, cutoff, model, cases, target, holdings, review, reports,
                     required, triggers, loss, relative, selected, budget, weights,
                     hypothetical=False, blocked=None):
    lines = [
        "# AEGIS | Committee decision report", "",
        "Educational simulation with zero real capital. The committee retains authorization.", "",
        "## Decision", "",
        f"- Evidence mode: {mode}",
        f"- Monitoring date: {as_of}",
        f"- Simulated capital: ${INITIAL_VALUE:,.2f}",
        f"- Draft signal: {'Withheld' if blocked else 'Escalate' if triggers else 'No policy threshold met'}",
        f"- Absolute loss limit: {loss:.2f}% (${INITIAL_VALUE * loss / 100:,.2f})",
        f"- Benchmark underperformance limit: {relative:.2f} percentage points",
        f"- Required cases: {', '.join(required)}",
        f"- Selected case: {selected}",
        f"- Historical optimizer target date: {target['date']}",
        "- Allocation type: " + ("Exploratory VOO/BIL weights" if hypothetical else
                                  "Hypothetical carry-forward of the historical optimizer target"),
        "- ETF weights: " + ", ".join(f"{ticker} {weight:.2%}" for ticker, weight in weights.items()),
        "- Benchmark: 60% SPY / 40% BND",
    ]
    if blocked:
        lines.append(f"- Stress outputs withheld: {blocked}")
    else:
        lines.extend(f"- Trigger: {trigger}" for trigger in triggers)
        trigger_price = "Unreachable" if budget.breach_price is None else f"${budget.breach_price:,.2f}"
        exposure = reports[selected]["portfolio"]["aapl_weight"]
        lines.extend([
            f"- Selected Apple exposure: {exposure:.3%} ({INITIAL_VALUE * exposure:,.2f} USD)",
            f"- Apple absolute-loss trigger: {trigger_price}",
            f"- Selected case absolute budget use: {budget.utilization:.2%}",
            f"- Selected case remaining capacity: {budget.remaining_usd:,.2f} USD",
        ])
    lines.extend(["", "## Selected model inputs", "",
                  f"- Reference close: ${REFERENCE_PRICE:.2f} on {VALUATION_DATE}",
                  f"- Model report date: {REPORT_DATE}",
                  "- Rate assumptions below use decimal fractions.",
                  *[f"- {key}: {value:.8g}" for key, value in sorted(model.assumptions.items())],
                  "- Each table row uses the model's effective case overrides.", "",
                  "## Model outputs", "",
                  "| Case | DCF / share | WACC | Terminal growth | Products margin | R&D / revenue | Capex / revenue | Apple weight | Pilot P&L | Benchmark P&L |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for name, case in cases.items():
        year = case["forecast"].iloc[0]
        margin = 1 - year["product_cogs"] / year["products"]
        report = reports.get(name)
        exposure = f"{report['portfolio']['aapl_weight']:.3%}" if report else "Withheld"
        pilot = f"{report['portfolio']['stress_usd']:+,.2f} USD" if report else "Withheld"
        benchmark = f"{report['benchmark']['stress_usd']:+,.2f} USD" if report else "Withheld"
        lines.append(f"| {name} | ${case['per_share']:.2f} | {case['wacc']:.2%} | {case['terminal_growth']:.2%} | "
                     f"{margin:.2%} | {year['rd'] / year['revenue']:.2%} | {year['capex'] / year['revenue']:.2%} | "
                     f"{exposure} | {pilot} | {benchmark} |")
    lines.extend(["", "## Evidence and human review", "", f"- Disclosure cutoff: {cutoff}",
                  f"- Holdings freshness limit: {MAX_HOLDINGS_AGE} days"])
    for ticker, row in holdings.items():
        lines.append(f"- {ticker} holdings as of {row['as_of'] or 'mandate assumption'}; "
                     f"source observed {row['observed_on']}.")
    if review:
        lines.extend([f"- Human review: {review['disposition']} by {review['reviewer']} on {review['reviewed_at']}",
                      f"- AI response: {review['capture']['model']} on {review['capture']['run_date']}"])
        if review["approved"]:
            sources = evidence_at(cutoff)
            for risk in review["approved"]["risks"]:
                source = sources[risk["source_id"]]
                lines.append(f"- Approved finding: {risk['risk_id']} → {risk['scenario_id']}. "
                             f"[{risk['source_id']}]({source['url']}), filed {source['filed']}.")
    else:
        lines.append("- Human review: pending. Disclosure clearance withheld.")
    lines.extend(["", "## Limitations", "",
                  "- This is an isolated Apple common-equity repricing at a historical close. Apple credit, "
                  "correlation, spillovers, market dislocations and shock trading costs are outside scope.",
                  "- The DCF is sensitive to terminal assumptions and capital costs. The freshness gate "
                  "applies to reviewed holdings. Policy limits are experimental.", ""])
    return "\n".join(lines)
