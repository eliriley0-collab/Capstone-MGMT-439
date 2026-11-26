"""Check the handoff using the dated illustration and an independent arithmetic answer."""
from datetime import date
import json
from pathlib import Path
from unittest import TestCase, main

from stress import AppleScenario, monitor


class StressChecks(TestCase):
    def setUp(self):
        self.holdings = json.loads(Path(__file__).with_name("holdings.json").read_text())
        self.portfolio = {"VOO": .05, "SPY": 0, "BND": 0, "VB": 0, "BIL": .95}
        self.scenario = AppleScenario("known answer", date(2026, 9, 24), date(2026, 10, 19), 200, 100)

    def report(self, as_of=date(2026, 11, 26)):
        return monitor(self.scenario, self.portfolio, self.holdings, as_of=as_of,
                       capital=100_000, max_age_days=60)

    def test_known_answer(self):
        report = self.report()
        self.assertAlmostEqual(report["portfolio"]["aapl_weight"], .0037)
        self.assertAlmostEqual(report["benchmark"]["aapl_weight"], .04422)
        self.assertAlmostEqual(report["portfolio"]["stress_usd"], -185)
        self.assertAlmostEqual(report["benchmark"]["stress_usd"], -2211)

    def test_refuses_use_at_historical_rebalance(self):
        with self.assertRaisesRegex(ValueError, "scenario was unavailable"):
            self.report(date(2025, 10, 31))

    def test_refuses_holdings_before_source_observation(self):
        with self.assertRaisesRegex(ValueError, "source not yet verified"):
            self.report(date(2026, 11, 25))

    def test_refuses_stale_holdings(self):
        with self.assertRaisesRegex(ValueError, "stale holdings"):
            self.report(date(2026, 11, 30))

    def test_refuses_missing_constituent_weight(self):
        del self.holdings["SPY"]
        with self.assertRaisesRegex(ValueError, "complete ETF universe"):
            self.report()


if __name__ == "__main__":
    main(verbosity=2)
