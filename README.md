# AEGIS — Investment Intelligence | FIN/MGMT 439

**AI use.** OpenAI Codex assisted with development, validation, experiment preparation, post-run interpretation and documentation. ChatGPT assisted with the presentation of evidence and review options. Purdue GenAI Studio interpreted Apple disclosures for human review.

**Ownership and purpose.** This is Elijah Riley's educational committee project. The final analysis and decision are his. This material is for education and does not constitute investment advice.

AEGIS connects Apple valuation research to ETF portfolio exposure and committee review. Elijah Riley recommends continuing the 12-month, $100,000 simulated pilot with zero real capital and approving AEGIS for human-supervised decision support. [Decision memo](docs/decision-memo.md)

The application code is frozen at `f5029745e25a47fb7fc7ce7b9c2b504b262ed243`. The submission branch adds written deliverables and evidence. [Submission manifest](docs/submission-manifest.md) · [Validation and AI use](docs/validation-and-ai-use.md)

## Reproduce

Verified with Python 3.9.6 and the pinned direct dependencies. Check out the [submission branch](https://github.com/eliriley0-collab/Capstone-MGMT-439/tree/aegis-investment-intelligence), then run from the cloned repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python verify_apple.py
python verify_published.py
python verify.py
python verify_stress.py
python verify_committee.py
python verify_ai.py
python verify_recorded_review.py
python reproduce_stress.py
streamlit run capstone_app.py
```

Open the local Streamlit URL and choose **Frozen research**. The Overview should show $100,000.00 simulated capital, 0.370% Apple exposure and a $270.78 Downside loss, with escalation under the $250.00 limit. **Current monitoring** withholds portfolio stress when holdings are stale. Public checks and the saved research replay require no vendor files or credentials. `verify.py` transparently skips the exact historical class in a clean workspace without the authorized snapshot. The retained Project 2 dashboard starts with `streamlit run app.py`. Its existing saved-output and synthetic-demo paths are preserved. The integrated application entry point is `capstone_app.py`. `committee.py` loads reviewed snapshots, checks their integrity and applies draft escalation thresholds. The original `app.py` remains a separate Project 2 entry point.

## AEGIS workspace

- **Overview** shows the Apple DCF range, Apple look-through exposure, the greatest absolute loss-budget utilization among required cases, and draft escalation. The evidence selector opens in the November 26, 2026 Frozen research replay. Current monitoring checks holdings against the current date.
- **Research → Reverse stress** solves for the Apple valuation where isolated equity losses reach the absolute limit. Remaining capacity is the absolute budget less the selected scenario loss, with gains consuming zero budget. The case comparison contrasts the frozen assumptions and historical optimizer target with the exploratory model under the same policy and required cases. The VOO/BIL sandbox preserves the minimum BIL floor and carries no mandate approval. Overview and Reverse stress offer a downloadable Markdown report for the displayed run.
- **AI intelligence** connects source excerpts, qualitative driver findings, human disposition and the resulting scenario requirements. The archived approval applies only to the frozen disclosure cutoff.

## Sources and modules

- `apple_inputs.py` supplies opening balances, operating drivers, capital-cost inputs, and peer inputs from the local October 19 executed notebook. `apple.py` accepts those inputs explicitly and computes the forecast, DCF, scenarios, sensitivity, reverse DCF, and peer cross-check. Amounts are USD millions except per-share amounts. `apple_baseline.json` records the source notebook SHA-256 and comparison targets extracted from its saved output.
- `engine.py`, `app.py`, `verify.py`, `verify_published.py`, `reproduce.py`, requirements, and the two Project 2 output JSONs are byte-identical to [Project 2 commit f6169fa](https://github.com/eliriley0-collab/Project-2-MGMT-439/commit/f6169faa95169eb6c4a192cc51b331c107ea732d). The copied files exclude all restricted vendor history. The original engine retains the five ETFs, 5% net return target, 5% BIL floor, 10 bps cost setting, benchmark-relative volatility cap, issuer/liquidity checks, 60% SPY / 40% BND benchmark, and stop on infeasibility.
- `stress.py` converts each Apple scenario into a signed price shock using the September 24 reference price of $335.92 and calculates look-through exposure using `holdings.json`. The example carries the last saved optimizer target (5% VOO / 95% BIL, October 31, 2025) forward as a hypothetical allocation on November 26, 2026. It does not use the September 2026 valuation or holdings in either historical rebalance.
- `evidence/` contains the observed command outputs and the reproducible stress illustration.

## How to read the stress

Apple repricing equals DCF per share divided by the reference price minus one. Each portfolio's Apple exposure is the sum of its ETF weights times the ETFs' direct Apple common-stock weights. Multiply exposure by repricing for the signed fraction of portfolio value, then by $100,000 to compare dollar effects at equal capital.

Issuer factsheets give September 30 weights of 7.4% for VOO and 7.37% for SPY. The source observation date is November 26. The BND, VB and BIL zeros are mandate-based assumptions about direct Apple common stock. Apple bonds, correlations, spillovers, accounting for trading costs under a shock, and ETF price/NAV dislocations are outside this calculation. The 60-day holdings freshness allowance is an illustrative caller setting. Future, stale, missing and not-yet-observed holdings trigger failures rather than an exposure estimate. The $335.92 reference is the September 24 regular-session close as listed by [Apple Investor Relations (Tickertech)](https://investor.apple.com/stock-price/default.aspx), cross-checked against the close column in [Yahoo Finance historical prices](https://finance.yahoo.com/quote/AAPL/history/). The stress uses this fixed historical scenario anchor and assigns no probability or forecast return.

## Validation interpretation

All 54 original check labels and outcomes were reproduced. Five are checks against externally anchored filing totals (some overlap), eight exercise scenario ordering, directional behavior or terminal-input rejection, and 41 are model-internal accounting, bridge or baseline-condition assertions. The filing anchors are hard-coded in the original checks. The six separately extracted saved-output targets provide regression evidence. Separate source checks corroborate the historical close. The share proxy, capital-cost inputs and Meta data retain their provenance limits. The terminal value, opening-period mismatch and simplified cash flow treatment remain material to interpretation.

`verify_published.py` passed all three published checks. A separate authorized local replay at the frozen AEGIS commit passed all six ETF tests and matched the saved JSON byte for byte. The clean workspace passed all seven verification scripts with the exact-history class skipped. [Clean regressions](evidence/final-validation/clean-regressions.txt) · [Authorized replay](evidence/final-validation/authorized-etf-replay.txt) The API handoff has five additional checks, including an arithmetic known answer and rejection of look-ahead, stale, and missing inputs.


## Draft escalation and data controls

The demo triggers committee review if any required scenario projects either a portfolio loss of **0.25% or more** of simulated capital or portfolio underperformance versus the benchmark of **0.10 percentage points or more**. Elijah Riley approved these defaults as experimental policy assumptions. Edits in the app are exploratory. At the defaults, the downside scenario breaches the absolute limit at about 0.27%, while the relative limit does not trigger. No outcome authorizes trading. The original Locked Changed-Input run and the AEGIS scenario lab serve separate purposes. See the [locked comparison](docs/locked-comparison.md) and [submission audit](docs/submission-readiness.md).

The app validates the frozen historical output and holdings files against reviewed hashes. It checks the reference price, historical target compliance, current DCF values, and the availability and freshness of the holdings. The supported September 30 equity snapshot is at most 60 calendar days old through November 29, 2026. The **Evidence mode** selector switches between the November 26 frozen replay and current-date checks. Refresh and review the holdings evidence before extending use beyond that window. The source factsheets can roll to future periods at the same URLs. The app bundles the reviewed values and links, rather than downloading updated values on launch.


## Purdue GenAI Studio disclosure review

Open **Intelligence** and select the evidence mode for the Purdue GenAI workflow.

- **Frozen research** reproduces the September 24, 2026 valuation and the November 26 monitoring demonstration with the original assumptions. The AI evidence cutoff is September 24. A newly executed AI review is dated at its actual execution and is a retrospective interpretation.
- **Current monitoring** uses the local current date for evidence availability and holdings age. Corporate sliders feed the current model. The reverse stress lab allows a separate exploratory Products gross margin and VOO/BIL mix. The model retains the September 24 reference price and the hypothetical historical ETF target. It adds the reviewed FY2026 filing once eligible. It does not claim to revalue Apple from a current close. The September holdings become stale after November 29 and current monitoring withholds the outcome until reviewed data are refreshed.

### Live API

Sign in at [Purdue GenAI Studio](https://genai.rcac.purdue.edu/), then create an API key under **Settings → Account → API Keys**. Copy `.env.example` to `.env` and fill in `GENAI_API_KEY` locally. The defaults are `GENAI_MODEL=gpt-oss:120b` and `GENAI_BACKEND=vllm`. If the model is unavailable to your account, use an accessible model ID and its documented serving backend. See [Purdue API setup](https://docs.rcac.purdue.edu/services/genai/api/) and [hosted models](https://docs.rcac.purdue.edu/services/genai/models/).

```sh
set -a
source ./.env
set +a
streamlit run capstone_app.py
```

The app reads the process environment. Keep the key in the local ignored file or your terminal environment. The live button sends the public evidence prompt and schema to Purdue's fixed HTTPS endpoint with redirects disabled. It exposes status classes and useful fallback messages without printing secrets or the provider error body.

### Review, saved output and manual fallback

If the API is unavailable, copy the exact prompt shown in the app into GenAI Studio. Choose **Manual fallback**, record the API blocker, actual model and run date, and paste the original JSON output. Select **accept**, **correct**, or **reject** and document your reasoning after comparing the narrative against the cited filing. Download the evidence record to preserve the exact prompt, original response, actual run date, model, review and approved response. **Saved response** loads that record without a network request, checks its prompt and cutoff, and requires fresh human review. Its origin is user-supplied metadata.

The machine gate validates JSON shape, source and exact evidence anchor, filing availability, permissible risk-driver-scenario links and qualitative narrative bounds. A named reviewer must decide whether the prose is supported. An approved AI spending interpretation makes the existing higher AI-cost scenario required for escalation. Base and downside always remain required. Upside remains exploratory. A rejected or missing review leaves the baseline draft signal visible with clearance withheld. The filings support the R&D linkage; the existing case also changes capex as a model assumption. AI cannot set either number.

The thresholds remain provisional. They apply to one isolated Apple equity shock and a hypothetical target, with no claim about optimal risk tolerance, empirical calibration, probability, portfolio-wide losses or trading authority. Phase 2B test fixtures are synthetic and stay in the test suite. Phase 2C captured a [genuine Purdue response](evidence/purdue-live-frozen-20261126T183448Z.json) that passed automated validation. Elijah Riley selected approval with qualifications for both interpretations. In **Frozen research**, **Recorded qualified approval** replays the saved review by default; the original response is preserved. See [validation and AI use](docs/validation-and-ai-use.md).

The original experiment is documented in the [locked comparison](docs/locked-comparison.md), [prediction commit](https://github.com/eliriley0-collab/Capstone-MGMT-439/commit/2b64beff7c05c6cb73a8ba9d72dc43bbadc1c288), and [preserved execution output](evidence/locked-handoff-run.json). The historical [procedure](docs/locked-handoff-procedure.md) documents how the experiment was set up.
