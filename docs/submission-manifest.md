# AEGIS capstone submission manifest

**Elijah Riley · FIN/MGMT 439**

- **Application freeze** `f5029745e25a47fb7fc7ce7b9c2b504b262ed243`
- **Submission branch** `main`
- **Status** Final submission package. Video 2 is retained at its verified runtime. Graders may omit evidence after 10:00.

| # | Submission item | Location and status |
| ---: | --- | --- |
| 1 | GitHub repository and README | [AEGIS GitHub repository — main](https://github.com/eliriley0-collab/Capstone-MGMT-439/tree/main) · [README](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/README.md) · [Frozen application commit](https://github.com/eliriley0-collab/Capstone-MGMT-439/commit/f5029745e25a47fb7fc7ce7b9c2b504b262ed243) |
| 2 | Visible executed output | [Integrated committee replay output](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/evidence/phase3a-outcome-comparison.json) · [Cross-component stress example](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/evidence/stress.json) · [Project 2 executed history](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/visible-output.json) |
| 3 | Optional deployed app | No deployment submitted. Run locally using the repository README. |
| 4 | Research evolution, Editions A/B | Not applicable under the [November 10 instructor ruling](https://github.com/CinderZhang/FIN43900-Fall2026/blob/main/PROJECT-SUBMISSION-ARCHITECTURE.md#markdown-not-pdf--project-2-and-the-capstone-owner-ruling-2026-10-13). |
| 5 | Decision memo | [docs/decision-memo.md](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/decision-memo.md) |
| 6 | Validation and AI use, including Locked Changed-Input Record | [docs/validation-and-ai-use.md](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/validation-and-ai-use.md) · [Independent reflection](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/locked-comparison.md) · [Original prediction commit](https://github.com/eliriley0-collab/Capstone-MGMT-439/commit/2b64beff7c05c6cb73a8ba9d72dc43bbadc1c288) · [Original run JSON](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/evidence/locked-handoff-run.json) |
| 7 | Video 1 · Capstone Video 1 | [Video 1 — AI workflow](https://youtu.be/5YVJAaKIr6Q) · YouTube, Unlisted · **5:12** (limit 6:00, within limit) |
| 8 | Video 1 corrected transcript | Brightspace attachment `transcript-video-1.txt`. [GitHub transcript](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/transcript-video-1.txt) |
| 9 | Video 2 · MGMT 439 Capstone Video 2 | [Video 2 — Technical walkthrough](https://youtu.be/_9Mba7nj0Ic) · YouTube, Unlisted · **12:28** (limit 10:00, over by 2:28). |
| 10 | Video 2 corrected transcript | Brightspace attachment `transcript-video-2.txt` matches the 12:28 upload. [GitHub transcript](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/transcript-video-2.txt) |
| 11 | Video 3 · MGMT 439 Capstone Video 3 | [Video 3 — Committee presentation](https://youtu.be/Pn-S2aMotWg) · YouTube, Unlisted · **7:04** (limit 8:00, within limit) |
| 12 | Video 3 corrected transcript | Brightspace attachment `transcript-video-3.txt`. [GitHub transcript](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/transcript-video-3.txt) |
| 13 | Launch-post draft | [docs/launch-post.md](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/launch-post.md). Publication is optional. |
| 14 | Load-bearing AI component | [ai_review.py → `call_purdue`, `validate_response`, `human_review`, `scenario_selection`](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/f5029745e25a47fb7fc7ce7b9c2b504b262ed243/ai_review.py) · [Validation record](https://github.com/eliriley0-collab/Capstone-MGMT-439/blob/main/docs/validation-and-ai-use.md) |

## Timestamped evidence index

Cues use elapsed times from the supplied transcripts. The recording durations agree with the current YouTube uploads to within one second. The opening frames of all three local recordings show the presenter on camera. Video 2 opens on the submitted GitHub repository. YouTube reports 7:04 for Video 3 in player metadata and rounds it to 7:05 in page metadata.

### Video 1 · AI workflow

- 0:00 — AI disclosure and ownership.
- 0:47 — Prior valuation and portfolio work, and how AI assisted integration.
- 1:24 — Purdue GenAI Studio findings checked against Apple disclosures and approved with qualifications.
- 2:12 — Evidence and financial-driver checks, followed by the Higher AI Cost scenario routing.
- 3:29 — Comparison of required scenarios and the change to committee review.
- 4:04 — Locked Changed-Input prediction, AI-off run, and reconciliation.

### Video 2 · Technical walkthrough

- 0:00 — Opening disclosure and submitted repository on screen.
- 0:27 — Application scope and README setup, validation, and launch.
- 1:18 — Entry point and valuation code, from inputs to per-share output at 3:30.
- 5:02 — Holdings input, benchmark exposure, and valuation-to-portfolio stress calculations.
- 6:03 — Committee thresholds and reverse stress, including the app result at 6:52.
- 7:26 — Locked Changed-Input test. Output comparison starts at 7:42 and the unchanged downside and committee decision are explained at 8:10.
- 8:34 — Failure mode: a target that passed its historical mandate breaches the absolute limit under the integrated downside stress.
- 8:54 — AI file and Purdue request function, then response validation at 9:19 and human review at 9:50. Scenario selection starts at 9:59 and continues past the cap.
- 10:24 — Model reproduction and clean environment checks. Input integrity, stale-holdings failure behavior, and limitations follow through 12:26. This evidence is beyond the 10:00 cap.

At 7:46 the supplied transcript renders the starting base valuation as $120.41. The on-screen locked table and the preserved run both show **$128.41 → $124.38**. The same video states $128.41 at 3:40. Use the linked locked record for the exact values.

### Video 3 · Committee presentation

- 0:00 — Opening disclosure. The local recording shows AEGIS already running on the Overview page.
- 0:42 — Two-part recommendation.
- 1:22 — Apple valuation and the portfolio loss-limit breach at 2:10.
- 2:50 — Reverse stress test and allocation sensitivity.
- 4:12 — AI findings, human review, and required scenario routing.
- 4:56 — Limitations and stale-data handling.
- 5:54 — Pilot conditions and triggers for reconsidering system approval.
- 6:52 — Committee ask.

## Access and final filing

- The submitter confirmed playback via all three unlisted links. Signed-out YouTube requests reported playable status for all three.
- Signed-out YouTube metadata listed English auto-captions for Videos 1 and 2 and returned no caption track for Video 3. The submitter confirmed captions. Independent verification of corrected YouTube tracks is pending. All three corrected plain-text transcripts are attached and linked.
- Published GitHub files were readable anonymously. The submitter confirmed the final assignment checks. Automated Brightspace access reached the sign-in page. The corrected transcripts are linked above and included as plain-text attachments.
- Apply the capstone Markdown and YouTube-link rules from the [capstone brief](https://github.com/CinderZhang/FIN43900-Fall2026/blob/main/projects/capstone-integrated-financial-analysis-system.md), [student checklist](https://github.com/CinderZhang/FIN43900-Fall2026/blob/main/projects/major-project-student-checklist.md), and [submission architecture](https://github.com/CinderZhang/FIN43900-Fall2026/blob/main/PROJECT-SUBMISSION-ARCHITECTURE.md). Attach the four Markdown files and three matching plain-text transcripts in the [Brightspace assignment](https://purdue.brightspace.com/d2l/le/content/1636012/viewContent/22157038/View) and retain the receipt.
