# Validation and AI use

**AI use.** OpenAI Codex assisted with development, validation, experiment preparation, post-run interpretation and documentation. ChatGPT helped present evidence and review options. Purdue GenAI Studio interpreted Apple disclosures subject to human review.

**Ownership and purpose.** I am Elijah Riley. The analysis and decisions are mine. This is educational work and does not constitute investment advice.

## Scope and evidence

Application code is frozen at `f5029745e25a47fb7fc7ce7b9c2b504b262ed243`. The submission branch adds documentation and test evidence. The corporate model passes Apple DCF outputs to a deterministic stress engine, which applies them to the ETF mix and compares the isolated modeled losses with two committee policy limits. [Frozen source](https://github.com/eliriley0-collab/Capstone-MGMT-439/commit/f5029745e25a47fb7fc7ce7b9c2b504b262ed243) · [Decision memo](decision-memo.md)

| Evidence or operating mode | Date boundary and permitted use |
| --- | --- |
| Apple research | September 24, 2026 valuation and $335.92 regular-session close. June-quarter opening balances and disclosures available by September 24 support the original model. The extracted notebook is dated October 19. |
| Project 2 history | Saved October 2024 and October 2025 rebalances with market data through September 30, 2026. These decisions use their own information cutoffs. Later Apple valuation and analytical holdings were not used in those rebalances. |
| Frozen monitoring illustration | November 26, 2026 replay of the October 31, 2025 optimizer target as a hypothetical mix. ETF equity holdings are dated September 30, observed November 26. The 0.25% absolute cap and 0.10 percentage-point relative cap are experimental. |
| Exploratory validation | Changed model assumptions, weights or limits exercise controls and policy behavior without changing the original locked record. |
| Current monitoring | Uses today's date to enforce source availability and refresh requirements. The FY2026 10-K filed November 3 may enter once eligible. September 30 holdings became stale after November 29. Current stress results are withheld pending refreshed and reviewed evidence. |

Source definitions, issuer links, the quote cross-check, and the raw data handling are documented with the code. The interest in BND, VB and BIL is treated as zero direct Apple common-equity exposure under the modeled mandates. ETF issuer URLs can roll to newer factsheets. Vendor inputs remain local. [README](../README.md) · [Reviewed holdings](../holdings.json) · [AI filing evidence](../ai_evidence.py)

## Executed validation

| Check | Result |
| --- | --- |
| Apple model known answers | 54 of 54 baseline checks passed and all six saved scenario or parameter results matched. Model-internal checks and filing anchors serve different purposes. |
| ETF historical replay | Published-output checks passed. A separate isolated run against the authorized checksum-matched snapshot passed all six ETF tests and reproduced the original output byte for byte. The cold checkout skips the exact-history class and still supports saved and synthetic views. |
| Cross-component contradiction | The historical optimizer target passed its mandate, but the later Downside stress breaches the pilot's absolute loss limit by $20.78. The pilot still beats the benchmark by 2.965 percentage points in that case. |
| Shared-input failure and robustness | The cutoff, first stale day, nonfinite DCF and zero-exposure cases were tested. Stale holdings block current portfolio impact even when the selected allocation has zero Apple exposure. The forward monitor reconciled the full-precision reverse threshold to $250.00. The display rounds the trigger to $108.95 per share. |
| Reproducibility | A detached clean checkout installed the pinned direct dependencies under Python 3.9.6, passed all seven scripts with the authorized-data skip, and launched in Chrome without a secret or vendor folder. Reproduced stress JSON matched the archived output byte for byte. |
| AI-output validation | Malformed output, unsupported evidence and driver mappings, timing gates, manual correction, saved import, absence of credentials and mocked API responses were covered. The genuine capture was replayed under the original evidence cutoff. |

[Clean regression log](../evidence/final-validation/clean-regressions.txt) · [Authorized ETF replay](../evidence/final-validation/authorized-etf-replay.txt) · [Objective scenarios and failures](../evidence/final-validation/objective-tests.txt) · [Browser and source checks](../evidence/final-validation/browser-and-remote.txt) · [Published stress output](../evidence/stress.json)

## Locked Changed-Input Record

I wrote my prediction and executed the original experiment with AI tools closed. AI assisted with development, experiment preparation and subsequent interpretation. The November 29 prediction changed Products gross margin from 36.8% to 35.0% and expected lower valuations, larger benchmark losses than pilot losses, and no loss-limit breach. The prediction’s written 8:01 p.m. does not explicitly name a time zone. The Git commit is dated 8:19:43 p.m. EST, the local push record 8:20:39 p.m. EST, and the original result file 8:21:12 p.m. EST. Those records corroborate the sequence. The JSON carries no embedded execution time. [Original prediction commit](https://github.com/eliriley0-collab/Capstone-MGMT-439/commit/2b64beff7c05c6cb73a8ba9d72dc43bbadc1c288) · [Local publication timeline](../evidence/final-validation/locked-timeline.txt)

Base moved from $128.41 to $124.38 per share. Base pilot loss rose from $228.56 to $233.01 and benchmark loss rose from $2,731.65 to $2,784.73. Higher AI Cost also declined. The separately specified Downside margin remained fixed, keeping its pilot loss at $270.78. Both runs escalated because that loss exceeded $250.00, even with relative outperformance. My initial expectation about valuation and relative sensitivity held in the affected cases. I overlooked that low exposure could still exceed the absolute budget. [My full comparison and reflection](locked-comparison.md) · [Original before/after JSON](../evidence/locked-handoff-run.json)

## Material AI uses and disposition

| Tool and recorded timing | Use, check and disposition |
| --- | --- |
| OpenAI Codex, application and test work reflected in November 26 baseline and December 8 development/validation commits, with December 8 submission drafting | Assisted extraction and implementation, scenario workflows, preparation of the locked runner, arithmetic and evidence checks, post-run interpretation, and documentation and recording outlines. Reproduced original checks and reviewed evidence. The original prediction, execution attestation, reflection and committee judgments come from the student. Historical Codex build/model identifiers were not preserved in the project records. |
| OpenAI ChatGPT, November 26 disclosure review | Presented filing evidence, review options and qualifications. The student selected the dispositions and supplied qualifications. Codex recorded them in the app. The historical ChatGPT model identifier was not recorded. |
| Purdue GenAI Studio, `gpt-oss:120b` on the `vllm` route, November 26, 2026 UTC | Generated a qualitative interpretation for the September 24 cutoff. The stored capture includes the exact prompt, original response, run metadata and validation outcome. The student approved with qualifications. |

Purdue identified R&D pressure and supplier/component pressure. I qualified the R&D finding because the filing supports a historical spending driver, while future spending magnitude and added capex are model assumptions. I qualified the component finding because it does not isolate the effect of component costs from the full Downside scenario. The gate checks input shape, exact source excerpts, filing eligibility and allowed risk-to-driver mappings. It cannot fully judge semantic support. A human reviewer compares the claim to its source and accepts, qualifies, corrects or rejects it before the result can affect monitoring. [Authenticated capture](../evidence/purdue-live-frozen-20261126T183448Z.json) · [Human review record](../evidence/phase3a-qualified-review.json) · [June-quarter SEC filing](https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm)

The genuine reviewed finding makes Higher AI Cost mandatory in addition to Base and Downside. The default escalation remains driven by Downside. In a separate exploratory test at 20% Products margin, a hypothetical 6% VOO / 94% BIL allocation and a 0.33% absolute limit, Base lost $324.02 and Downside $324.94. Higher AI Cost lost $335.99 against the $330 limit. With financial inputs held fixed, only the policy that includes the approved AI-linked case escalates. AEGIS calculates scenario values and losses. Purdue supplies qualitative interpretation and does not set inputs or authorize transactions. No new authenticated Purdue call was made during the final audit. [AI component and guard](../ai_review.py) · [Frozen approval comparison](../evidence/phase3a-outcome-comparison.json) · [Exploratory validation](../evidence/final-validation/objective-tests.txt)

## Material limitations and controls

- The DCF depends on terminal assumptions, capital costs, the diluted-share proxy, peer comparability and a simplified cash-flow convention. The $335.92 reference is historical.
- The November 26 stress is a single-equity shock with frozen, rounded ETF holdings. It omits Apple credit, correlated moves, spillovers, execution costs and ETF market/NAV dislocations. The loss limits are instructional policy assumptions without empirical calibration.
- Use the published, dated snapshot for research replay. Current decision use depends on refreshed holdings passing the existing evidence checks. Research assumptions and hypothetical allocations require review before broader use.
- Continue only the simulated pilot. Human review retains final investment authority. Reconsider tool approval if arithmetic, AI evidence validation or data-quality gates fail. [Decision memo](decision-memo.md) · [Requirement audit](submission-readiness.md)
