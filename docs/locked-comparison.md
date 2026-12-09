# Locked changed-input comparison

**Student reflection.** Elijah Riley supplied the conclusions and attestation below after the run. OpenAI Codex organized the record, checked the saved figures and assisted with development, experiment preparation and subsequent interpretation. The original prediction and execution output are preserved. This is educational work. The analysis and decision are mine and do not constitute investment advice.

## Prediction and execution record

The locked change reduced Apple's Products gross margin from **36.8% to 35.0% of Products revenue**. The prediction expected lower DCF value, larger losses for both portfolios with a greater effect on the benchmark, and no absolute or relative threshold breach. The frozen application baseline was `12cd1b326b2590c9d26f7dcd1950c3a13d271b6e`. The recorded comparison holds the scenario overrides, allocations, scenario requirements, holdings, price anchor and policy limits fixed. [Original prediction commit](https://github.com/eliriley0-collab/Capstone-MGMT-439/commit/2b64beff7c05c6cb73a8ba9d72dc43bbadc1c288)

The prediction states November 29, 2026 at 8:01 p.m. without an explicit time zone. Git records the prediction commit at 8:19:43 p.m. EST and the local push reflog records an update at 8:20:39 p.m. EST. The saved result file was created and last modified at 8:21:12 p.m. EST. These records corroborate the order. The JSON contains no embedded execution timestamp and the audit did not establish a separate server-side push receipt. [Preserved timeline](../evidence/final-validation/locked-timeline.txt)

| Required case | Apple DCF/share before → after | Pilot P&L before → after | Benchmark P&L before → after |
| --- | ---: | ---: | ---: |
| Base | $128.41 → $124.38 | −$228.56 → −$233.01 | −$2,731.65 → −$2,784.73 |
| Downside | $90.08 → $90.08 | −$270.78 → −$270.78 | −$3,236.20 → −$3,236.20 |
| Higher AI Cost | $119.35 → $115.32 | −$238.54 → −$242.98 | −$2,850.86 → −$2,903.94 |

The recorded output was **Escalate to committee review** in both passes. The Downside case uses its own Products margin override. The unchanged $270.78 pilot loss exceeded the $250.00 absolute limit, even though the pilot outperformed its benchmark in that case by 2.965 percentage points. The relative underperformance limit was 0.10 percentage points and did not trigger. [Original execution output](../evidence/locked-handoff-run.json) · [Independent arithmetic check](../evidence/final-validation/objective-tests.txt)

## My reflection

1. I correctly predicted that reducing Apple’s gross margin would decrease its valuation because lower profitability reduces projected free cash flows. Base and Higher AI Cost moved in that direction. Downside did not move because its own margin assumption overrides the changed input.
2. I correctly predicted that the benchmark would be more negatively affected because it contained greater indirect exposure to Apple. Its Apple exposure was 4.422% versus 0.370% for the pilot.
3. I overlooked the possibility that even a portfolio with minimal Apple exposure could breach its risk limit under unfavorable conditions. I expected the pilot to stay within the limits, but Downside exceeded the absolute limit in both passes.
4. I learned that a portfolio can outperform its benchmark while still exceeding its own acceptable loss limit.
5. AI tools were closed when I wrote my original prediction and executed the experiment. AI assisted with development, experiment preparation and subsequent interpretation.
