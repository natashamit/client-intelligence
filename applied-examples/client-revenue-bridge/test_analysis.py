import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from analyze import analyze, ROOT


class RevenueAnalysisTests(unittest.TestCase):
    def test_total_bridge(self):
        bridge, _ = analyze()
        total = bridge[0]
        self.assertEqual(total["prior_revenue_usd"], 4450)
        self.assertEqual(total["current_revenue_usd"], 5300)
        self.assertEqual(total["new_revenue_usd"], 1000)
        self.assertEqual(total["expansion_usd"], 700)
        self.assertEqual(total["contraction_usd"], -200)
        self.assertEqual(total["no_current_revenue_usd"], -650)
        self.assertEqual(total["net_change_usd"], 850)
        self.assertEqual(total["growth_pct"], 19.10)

    def test_segment_reconciliation(self):
        bridge, _ = analyze()
        for key in (
            "prior_revenue_usd", "current_revenue_usd", "new_revenue_usd",
            "expansion_usd", "contraction_usd", "no_current_revenue_usd",
            "net_change_usd"
        ):
            self.assertEqual(sum(row[key] for row in bridge[1:]), bridge[0][key])

    def test_concentration(self):
        _, concentration = analyze()
        self.assertEqual(concentration["revenue_generating_clients"], 6)
        self.assertEqual(concentration["top_three_revenue_usd"], 3900)
        self.assertEqual(concentration["top_three_share_pct"], 73.58)

    def test_duplicate_id_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "duplicate.csv"
            original = (ROOT / "synthetic_clients.csv").read_text()
            path.write_text(original + "C001,Enterprise,0,100\n")
            with self.assertRaises(sqlite3.IntegrityError):
                analyze(path)

    def test_zero_prior_revenue_has_undefined_growth(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "zero.csv"
            path.write_text(
                "client_id,segment,prior_revenue_usd,current_revenue_usd\n"
                "C001,Enterprise,0,100\n"
            )
            bridge, concentration = analyze(path)
            self.assertIsNone(bridge[0]["growth_pct"])
            self.assertEqual(concentration["top_three_share_pct"], 100.0)

    def test_zero_current_revenue_has_undefined_concentration(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "zero.csv"
            path.write_text(
                "client_id,segment,prior_revenue_usd,current_revenue_usd\n"
                "C001,Enterprise,100,0\n"
            )
            bridge, concentration = analyze(path)
            self.assertEqual(bridge[0]["growth_pct"], -100.0)
            self.assertIsNone(concentration["top_three_share_pct"])


if __name__ == "__main__":
    unittest.main()
