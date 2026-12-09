# AEGIS brings the Apple valuation debate into the portfolio risk meeting

**AI use.** OpenAI Codex assisted with development, validation, experiment preparation, subsequent interpretation and this draft. ChatGPT helped present evidence and review options. Purdue GenAI Studio interpreted Apple disclosures for human review.

**Ownership and purpose.** I am Elijah Riley. I own the analysis and decisions. This is an educational prototype and does not constitute investment advice.

Imagine an investment committee reviewing two reports. The equity analyst sees downside in Apple’s valuation. The portfolio analyst sees a small Apple position and expects the portfolio to hold up better than its benchmark. Both can be right, and the committee can still have a problem. If the modeled loss exceeds the portfolio’s own limit, benchmark outperformance offers little comfort.

AEGIS is a decision-support prototype built around that gap. It carries a corporate valuation scenario through the portfolio’s indirect holdings, shows how much loss capacity remains and records why the result warrants committee attention. Its intended users are research analysts and investment teams that need to explain how a company-level development could affect an allocation or monitoring decision.

## One scenario, from company to committee

The demonstration links an Apple discounted cash flow model to a simulated ETF pilot. Apply an Apple valuation scenario, and AEGIS measures the implied repricing from a dated reference close. It then uses reviewed ETF constituent weights to estimate direct Apple equity exposure and compares the resulting pilot and benchmark losses at equal simulated capital.

In the frozen replay, the pilot had only 0.370% look-through Apple exposure. Its modeled downside loss was still $270.78 on $100,000 of simulated capital, above its $250.00 absolute limit. The benchmark lost substantially more in the same scenario. Comparing those outcomes side by side makes the committee’s decision easier to explain. The pilot can beat its benchmark and still exceed the loss the committee agreed to tolerate. [Executed comparison](../evidence/phase3a-outcome-comparison.json)

The application also works backward from the budget. It solves for the Apple valuation where the portfolio first reaches the absolute limit. At the historical target carried into the replay, that value is $108.95 per share when rounded for display. An analyst can explore a different margin assumption, hypothetical ETF mix or loss limit, then download a report recording the selected inputs, outputs, evidence dates and review status.

## Where AI contributes

Company disclosures describe mechanisms and uncertainties that deserve analyst attention. Purdue GenAI Studio interpreted Apple’s discussion of rising infrastructure costs and mapped it to a potential R&D pressure. After checking the filing, I approved the interpretation with qualifications. The disclosure supported the R&D linkage. The spending amounts and added capex in the stress case came from the model’s assumptions.

That qualification matters because the AI review changes the work the committee must do. After human approval, the predefined Higher AI Cost scenario enters the required loss checks. In the frozen defaults, Downside still determines the escalation. In a separate exploratory test, Higher AI Cost alone breached the chosen limit, and requiring it changed the policy signal. The same valuations and portfolio losses were used before and after the approval test. The application applies the policy, and people retain authority over any investment decision. [Validation evidence](validation-and-ai-use.md)

## What a commercial version would need

A prospective buyer should evaluate AEGIS on whether it reduces the time needed to trace a risk from a filing, through an assumption, to a portfolio decision that can be audited. A useful workflow would let analysts and risk reviewers inspect the same scenario, see who approved a finding, and retrieve the evidence used in a committee meeting.

The prototype covers Apple and a small ETF universe. It uses a dated reference close and reviewed holdings. Current monitoring withholds portfolio outputs when the holdings are stale. The stress isolates common-equity repricing, leaving credit and broader market effects outside the calculation. These limits define the scope of the demonstration.

A commercial version would require licensed and regularly refreshed holdings and market data, wider company and portfolio coverage, stronger operational and audit controls, and validation across market regimes. Broader stress coverage and committee workflow integration are product opportunities. Claims about adoption, accuracy in live use or investment performance would require evidence from those stages.

## The next decision

My recommendation is to continue the simulated pilot and approve AEGIS for human-supervised decision support. Real-capital deployment should wait until the 12-month pilot is complete, the inputs are current, coverage is broader and the portfolio has shown that it can stay within its limits.

For now, the demo asks a concrete committee question. Given a dated scenario and an agreed loss limit, can we trace the result and explain the action it calls for? [Decision memo](decision-memo.md) · [Reproduce the app](../README.md)
