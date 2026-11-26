"""Reviewed evidence and allowable model-driver mappings for the disclosure review."""
from datetime import date

QUARTER = "https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm"
ANNUAL = "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm"
EVIDENCE = {
    "Q3_COMPONENTS": {
        "filed": "2026-07-31", "url": QUARTER, "section": "MD&A, Macroeconomic Conditions",
        "context": "Apple reports supply constraints and increasing component costs, including memory. "
                   "Raising prices may fail to offset the costs and may weaken demand.",
        "quote": "supply constraints and increasing costs for components",
        "risk": "component_pressure", "drivers": ["products_gross_margin", "products_growth"],
        "scenario": "downside",
    },
    "Q3_AI_RD": {
        "filed": "2026-07-31", "url": QUARTER, "section": "MD&A, Research and Development",
        "context": "Apple attributes higher research expense in part to infrastructure spending including AI "
                   "investment, alongside headcount costs. The discussion does not isolate future AI capex.",
        "quote": "including investments in artificial intelligence",
        "risk": "ai_spending", "drivers": ["rd_pct_revenue"], "scenario": "higher_ai_cost",
    },
    "FY26_AI_RD": {
        "filed": "2026-11-03", "url": ANNUAL, "section": "Item 7, Research and Development",
        "context": "The annual filing again attributes higher research expense partly to infrastructure "
                   "including AI investment, and to headcount. This does not quantify forward AI capex.",
        "quote": "higher infrastructure-related costs, including investments in artificial intelligence",
        "risk": "ai_spending", "drivers": ["rd_pct_revenue"], "scenario": "higher_ai_cost",
    },
}


def evidence_at(cutoff):
    return {key: row for key, row in EVIDENCE.items() if date.fromisoformat(row["filed"]) <= cutoff}
