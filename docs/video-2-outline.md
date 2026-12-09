# Video 2 outline · Technical walkthrough and validation

**Target 9:20 · Maximum 10:00.** Planned times for recording. Keep your face on camera and captions enabled. Open the submission branch and use the clean local environment.

| Planned time | Show and explain |
| --- | --- |
| 0:00–0:25 | Open with AI and ownership disclosures. State that Codex assisted with development, validation, experiment preparation, subsequent interpretation and documentation, ChatGPT helped present evidence and review options, and Purdue GenAI Studio interpreted disclosures. State that you own the analysis and decisions and that this is educational work and does not constitute investment advice. |
| 0:25–1:20 | Show the frozen commit and README. Explain setup with Python 3.9.6, the pinned requirements and the Streamlit start command. Point out that Frozen research works without Purdue credentials or vendor data. |
| 1:20–2:45 | Walk through `apple_inputs.py` and `apple.py`. Track the Products margin assumption through free cash flow to DCF per share. Distinguish Base from the Downside case's own override. |
| 2:45–4:00 | Follow the valuation into `stress.py` and `committee.py`. Explain the implied repricing, ETF-weighted Apple exposure, equal-capital pilot and benchmark losses, and absolute/relative conditions. Explain reviewed hashes and date gates. |
| 4:00–5:10 | Open Research → Reverse stress. Show the Apple trigger of $108.95 rounded and the arithmetic check that the full-precision value maps back to a $250 loss. Distinguish the historical optimizer mix from hypothetical controls. |
| 5:10–6:30 | Show the cross-component conflict and shared-input failure. The historical mandate passes, but the later Downside loses $270.78 while outperforming the benchmark. Switch to Current monitoring to show stale-data withholding. |
| 6:30–7:30 | Show `ai_review.py` and the qualified review. Distinguish model interpretation, code gates and analyst judgment. Point to archived capture and replay. |
| 7:30–8:35 | Show the clean-suite log and authorized historical replay. Explain why the cold checkout skips exact vendor-history tests and how the separate authorized run reproduced the saved JSON. |
| 8:35–9:20 | State the limits and show the downloadable committee report. Cover the dated reference price, isolated equity shock and 60-day holdings rule. |

On-screen evidence. [README](../README.md) · [Clean checks](../evidence/final-validation/clean-regressions.txt) · [Historical replay](../evidence/final-validation/authorized-etf-replay.txt) · [Boundary and contradiction tests](../evidence/final-validation/objective-tests.txt)
