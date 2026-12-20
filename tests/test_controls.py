import copy
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.controls import load_case, review, amount


class ControlReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = load_case(ROOT / "data")
        cls.issues, cls.funds = review(cls.case)

    def categories(self):
        return {x["category"] for x in self.issues}

    def test_three_funds_and_20_positions(self):
        self.assertEqual(len(self.case["funds"]), 3)
        self.assertEqual(len(self.case["holdings"]), 20)

    def test_expected_number_of_open_items(self):
        self.assertEqual(len(self.issues), 9)

    def test_issuer_grouped_across_two_securities(self):
        self.assertTrue(any(x["fund_id"]=="FUND-A" and x["item"]=="Northwind Group" and
                            x["category"]=="Issuer limit" for x in self.issues))

    def test_second_issuer_limit(self):
        self.assertTrue(any(x["fund_id"]=="FUND-B" and x["category"]=="Issuer limit" for x in self.issues))

    def test_asset_eligibility(self):
        self.assertTrue(any(x["item"]=="A-007" and x["category"]=="Asset eligibility" for x in self.issues))

    def test_missing_isin(self):
        self.assertTrue(any(x["item"]=="C-007" and x["category"]=="Missing identifier" for x in self.issues))

    def test_stale_price(self):
        self.assertTrue(any(x["item"]=="C-002" and x["category"]=="Stale price" for x in self.issues))

    def test_position_difference(self):
        self.assertTrue(any(x["item"]=="A-005" and x["category"]=="Position difference" for x in self.issues))

    def test_custody_only_position(self):
        self.assertTrue(any(x["item"]=="A-X99" and x["category"]=="Unmatched custody position" for x in self.issues))

    def test_cash_difference_650(self):
        self.assertTrue(any(x["item"]=="B-OPER" and x["category"]=="Cash difference" and
                            amount(x["difference"])==650 for x in self.issues))

    def test_missing_custody_cash_statement(self):
        self.assertTrue(any(x["item"]=="C-SETTLE" and x["category"]=="Missing custody account" for x in self.issues))

    def test_nav_ties_to_accounting_sources(self):
        self.assertTrue(all(amount(x["nav_tie_difference_pln"])==0 for x in self.funds))

    def test_cash_tolerance_one_pln_is_allowed(self):
        case=copy.deepcopy(self.case)
        for row in case["cash"]:
            if row["fund_id"]=="FUND-B" and row["entry_id"]=="B-T02" and row["source"]=="CUSTODY":
                row["amount_pln"] = "9999.50"
        flags,_=review(case)
        self.assertFalse(any(x["item"]=="B-OPER" and x["category"]=="Cash difference" for x in flags))

    def test_duplicate_holding_detected(self):
        case=copy.deepcopy(self.case)
        case["holdings"].append(dict(case["holdings"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate holding"):
            review(case)

    def test_unrecognized_fund_detected(self):
        case=copy.deepcopy(self.case)
        case["cash"][0]["fund_id"]="OTHER"
        with self.assertRaisesRegex(ValueError, "Unknown fund"):
            review(case)

    def test_future_cash_excluded_at_cutoff(self):
        case=copy.deepcopy(self.case)
        case["cash"].append({"fund_id":"FUND-A","account_id":"A-OPER","source":"FA", 
                             "entry_id":"A-LATE","settlement_date":"2026-12-01","amount_pln":"10000"})
        issues,funds=review(case)
        self.assertEqual(len(issues), len(self.issues))
        self.assertEqual(funds[0]["nav_tie_difference_pln"], "0.00")

    def test_future_price_is_rejected(self):
        case=copy.deepcopy(self.case)
        case["holdings"][0]["price_date"]="2026-12-01"
        with self.assertRaisesRegex(ValueError,"Price date later"):
            review(case)


    def test_report_item_count_is_derived_not_hardcoded(self):
        import tempfile
        from src.controls import write_outputs
        with tempfile.TemporaryDirectory() as td:
            write_outputs(Path(td), self.issues[:2], self.funds, date(2026,11,30))
            report = (Path(td)/'reports'/'control_report.md').read_text(encoding='utf-8')
            self.assertIn('**2 items**', report)
            self.assertIn('2 items remain open', report)
            self.assertNotIn('All nine items', report)
            write_outputs(Path(td), [], self.funds, date(2026,11,30))
            no_flags=(Path(td)/'reports'/'control_report.md').read_text(encoding='utf-8')
            self.assertIn('No open exception items', no_flags)


if __name__=="__main__":
    unittest.main()
