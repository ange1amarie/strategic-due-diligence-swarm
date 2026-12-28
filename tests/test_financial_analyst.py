"""Run with: python3 -m unittest"""
import copy
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from swarm import config, sec
from swarm.financial_analyst import analyze

REVENUE = "RevenueFromContractWithCustomerExcludingAssessedTax"

# Read from the statements in WD-40's 10-K filed October 26, 2026 (pages F-3, F-4
# and the cash flow statement). Kept apart from the SEC data file on purpose.
FROM_THE_FILING = {
    "Revenue": 687_993_000,
    "Gross profit": 380_495_000,
    "Operating income": 108_937_000,
    "Operating cash flow": 104_977_000,
    "Total debt": 800_000 + 85_249_000,
}


class FinancialAnalystTests(unittest.TestCase):
    def setUp(self):
        self.facts, _ = sec.load_company("WDFC", offline=True)

    def records(self, tag):
        return self.facts["facts"]["us-gaap"][tag]["units"]["USD"]

    def results(self, **kwargs):
        return {f.name: f for f in analyze(self.facts, **kwargs)}

    def test_five_figures_match_the_filing(self):
        found = self.results()
        self.assertEqual({n: f.value for n, f in found.items()}, FROM_THE_FILING)
        for f in found.values():
            self.assertEqual((f.period_end, f.confidence), ("2026-08-31", "high"))

    def test_every_figure_has_a_source(self):
        for f in self.results().values():
            for s in f.sources:
                self.assertEqual(s.filing_date, "2026-10-26")
                self.assertIn("/105132/000010513226000091/", s.url)

    def test_total_debt_is_labeled_a_calculation(self):
        debt = self.results()["Total debt"]
        self.assertEqual(debt.kind, "calculation")
        self.assertEqual(len(debt.sources), 2)

    def test_filing_year_is_not_mistaken_for_figure_year(self):
        labeled_2026 = {r["val"] for r in self.records(REVENUE)
                        if r["fy"] == 2026 and r["form"] == "10-K"}
        self.assertGreater(len(labeled_2026), 1)  # the trap is in the real data
        self.assertEqual(self.results()["Revenue"].value, 687_993_000)
        self.assertEqual(self.results(year_end="2025-08-31")["Revenue"].value, 619_985_000)

    def test_quarterly_figure_is_ignored(self):
        self.records(REVENUE).append({
            "start": "2026-06-01", "end": "2026-08-31", "val": 1, "accn": "x-26-1",
            "form": "10-K", "filed": "2026-10-26"})
        self.assertEqual(self.results()["Revenue"].value, 687_993_000)

    def test_restated_figure_shows_both_values(self):
        old = copy.deepcopy(self.records(REVENUE)[-1])
        self.records(REVENUE).append({**old, "val": 680_000_000, "form": "10-K/A",
                                      "accn": "0000105132-26-000999", "filed": "2026-12-01"})
        revenue = self.results()["Revenue"]
        self.assertEqual(revenue.value, 680_000_000)
        self.assertEqual([s.value for s in revenue.earlier_values], [687_993_000])
        self.assertEqual(revenue.confidence, "medium")

    def test_missing_debt_is_not_treated_as_zero(self):
        del self.facts["facts"]["us-gaap"]["DebtCurrent"]
        debt = self.results()["Total debt"]
        self.assertEqual((debt.status, debt.value), ("missing", None))

    def test_figure_missing_for_latest_year_does_not_fall_back(self):
        self.records("GrossProfit")[:] = [r for r in self.records("GrossProfit") if r["end"] < "2026-01-01"]
        self.assertEqual(self.results()["Gross profit"].status, "missing")

    def test_disagreeing_fields_are_not_resolved_silently(self):
        other = copy.deepcopy(self.records(REVENUE)[-1])
        other["val"] = 700_000_000
        self.facts["facts"]["us-gaap"]["Revenues"] = {"units": {"USD": [other]}}
        revenue = self.results()["Revenue"]
        self.assertEqual(revenue.status, "missing")
        self.assertIn("disagree", revenue.note)

    def test_continuing_operations_cash_flow_is_used_but_flagged(self):
        concepts = self.facts["facts"]["us-gaap"]
        tag = "NetCashProvidedByUsedInOperatingActivities"
        concepts[tag + "ContinuingOperations"] = concepts.pop(tag)
        cash = self.results()["Operating cash flow"]
        self.assertEqual((cash.value, cash.confidence), (104_977_000, "medium"))
        self.assertIn("continuing operations only", cash.note)

    def test_credit_line_alone_is_used_only_when_no_other_debt_exists(self):
        concepts = self.facts["facts"]["us-gaap"]
        record = {**concepts["DebtCurrent"]["units"]["USD"][-1], "val": 0}
        del concepts["DebtCurrent"], concepts["LongTermDebtNoncurrent"]
        concepts["LineOfCredit"] = {"units": {"USD": [record]}}
        self.assertEqual(self.results()["Total debt"].value, 0)
        concepts["SeniorNotes"] = {"units": {"USD": [{**record, "val": 5_000_000}]}}
        self.assertEqual(self.results()["Total debt"].status, "missing")

    def test_unknown_offline_company_is_refused(self):
        with self.assertRaises(LookupError):
            sec.load_company("NOPE", offline=True)


class SecClientTests(unittest.TestCase):
    """Uses a stand-in for the SEC's servers."""

    def test_identifies_us_and_caches(self):
        replies = [{"0": {"cik_str": 105132, "ticker": "WDFC", "title": "WD 40 CO"}},
                   {"cik": 105132, "facts": {}}]
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(config, "CACHE_DIR", Path(folder)), \
                mock.patch.dict(os.environ, {"SEC_USER_AGENT": "Test test@example.com"}), \
                mock.patch("urllib.request.urlopen",
                           side_effect=[io.BytesIO(json.dumps(r).encode()) for r in replies]) as web:
            sec.load_company("wdfc")
            sec.load_company("wdfc")  # served from the local copy
        self.assertEqual(web.call_count, 2)
        requests = [call.args[0] for call in web.call_args_list]
        self.assertTrue(all(r.get_header("User-agent") == "Test test@example.com" for r in requests))
        self.assertTrue(requests[1].full_url.endswith("/CIK0000105132.json"))

    def test_refuses_to_run_without_identification(self):
        with mock.patch.dict(os.environ, {"SEC_USER_AGENT": ""}):
            with self.assertRaises(RuntimeError):
                config.sec_user_agent()


if __name__ == "__main__":
    unittest.main()
