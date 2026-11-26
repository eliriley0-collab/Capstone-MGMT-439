# Validation and AI use

OpenAI Codex implemented and tested the Phase 2B disclosure workflow and helped draft this record. Elijah Riley owns the analysis and decision. This is educational work and does not constitute investment advice.

## Evidence and decision handoff

The frozen September 24 evidence set uses Apple's June-quarter Form 10-Q, filed July 31, 2026. Current monitoring can also use the September-year-end 10-K filed November 3, 2026. The latter never enters frozen research or the Project 2 historical rebalances. The exact excerpts, source IDs, narrative context, and mappings are in [ai_evidence.py](../ai_evidence.py).

The AI component is [ai_review.py](../ai_review.py) and its entry point is `call_purdue`. `validate_response` checks exact fields, permitted source IDs and quotes, the filing cutoff, and allowed risk, driver and scenario links. `human_review` requires review disposition, rationale and source attestation before an interpretation can affect the run. `scenario_selection` makes the predefined higher AI-cost case required when approved evidence supports AI spending pressure. Base and downside remain mandatory. The current DCF supplies prices to the deterministic exposure calculation, and the escalation function evaluates required scenarios. The model supplies no input values, forecasts or orders.

Higher R&D spending is evidenced in the disclosure. Capex in the combined stress case is a sensitivity assumption. Source validation can detect invented citations, unauthorized driver mappings, numeric fields and certain quantitative claims. It cannot establish that every qualitative inference follows from the cited text. Human review is responsible for that step. The holdings weights, pilot mix and $335.92 price anchor have the dated limitations described in the [README](../README.md).

The **0.25% absolute portfolio loss** and **0.10 percentage-point relative underperformance** limits are student-approved experimental policy assumptions. They use modeled losses for a single equity shock and have no empirical calibration or live-trading authority. The student also approved the 60-day holdings freshness limit for this experiment. Missing, altered, unavailable or stale required inputs withhold monitoring clearance.

## Executed checks

- [AI checks](../evidence/ai-checks.txt) exercise malformed JSON, invalid scenarios, unsupported citations and drivers, evidence timing, missing credentials, mocked API failures and successful transport envelopes, saved-record validation and human correction. In one synthetic fixture the draft wrongly maps a disclosure to capex. The guard rejects it. The synthetic reviewer changes the driver to R&D, after which the higher AI-cost scenario becomes mandatory. This is a test fixture.
- [Apple checks](../evidence/apple-checks.txt), [published portfolio checks](../evidence/etf-published-checks.txt), [public dashboard checks](../evidence/etf-clean-tests.txt), [stress checks](../evidence/stress-checks.txt) and [committee checks](../evidence/committee-checks.txt) document baseline and app regressions. The exact historical test class skips in the public workspace without the authorized vendor snapshot.

## Genuine response and student review

Phase 2C captured an authenticated Purdue response for the frozen September 24 evidence cutoff. The [live capture](../evidence/purdue-live-frozen-20261126T183448Z.json) preserves the exact prompt and original response, request settings, model ID, UTC timestamps, and passing automated validation. The saved-response importer reproduced the result. Elijah Riley personally reviewed the response and selected **approve with qualifications** for both risks. For AI spending, future spending magnitude and additional capex are model assumptions rather than management guidance. For component pressure, the filing supports cost and supply risks, and the full Downside valuation cannot be attributed solely to component pressure. ChatGPT assisted with presenting evidence, review options and qualifications. Codex transcribed the student's selected dispositions and qualifications through the Streamlit form. This was an AI-assisted review.

The [review record](../evidence/phase3a-qualified-review.json) preserves the qualifications separately from the original AI response. The [executed app comparison](../evidence/phase3a-outcome-comparison.json) shows the mandatory set expanding from Base and Downside to Base, Downside and Higher AI Cost. The outcome remained draft escalation to committee review. The Downside absolute loss of 0.27% ($270.78) was the sole trigger under the experimental defaults. Higher AI Cost did not trigger either limit. The committee retains system and trading authority.

The designated capstone Locked Changed-Input Record was neither authored nor executed through Phase 3A. See the [manual procedure](locked-handoff-procedure.md).
