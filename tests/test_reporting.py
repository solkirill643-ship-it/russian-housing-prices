import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.reporting import report, verify

RESULTS = Path(__file__).resolve().parents[1] / "results"


class ReportingTests(unittest.TestCase):
    def test_report_regenerates_four_charts_and_html(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for path in RESULTS.glob("*.json"):
                (folder / path.name).write_bytes(path.read_bytes())
            with patch("sys.argv", ["report.py", "--results", str(folder), "--output", str(folder / "view")]):
                report.main()
            page = (folder / "view/index.html").read_text(encoding="utf-8")
            self.assertIn("193\u00a0407", page)
            self.assertIn("99,8%", page)
            for name in ("geography.png", "quarterly.png", "housing.png", "sources.png"):
                self.assertIn(f'src="{name}"', page)
                self.assertTrue((folder / "view" / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_report_handles_missing_estimate_and_interval(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            report.association_chart([
                dict(region=47, characteristic="median_building_year",
                     within_district_rank_correlation=None, district_bootstrap_95=None),
                dict(region=78, characteristic="median_building_year",
                     within_district_rank_correlation=0.2, district_bootstrap_95=None),
            ], folder / "housing.png")
            self.assertGreater((folder / "housing.png").stat().st_size, 0)
            report.write_view(
                folder / "index.html", [],
                [dict(region=47, recent="2026-01-01", minimum_in_both_periods=10,
                      raw_change_pct=-7.4, panel_change_pct=None, coverage_recent_pct=0.0)],
                [], dict(period="2026-01-01", national=dict(median_rub_m2=100_000, observations=100),
                         northwest_regions=[]),
                [], [], [],
            )
            self.assertIn("<td>-7,4%</td><td>нет данных</td><td>0,0%</td>",
                          (folder / "index.html").read_text(encoding="utf-8"))

    def test_verify_accepts_release_and_rejects_mismatched_results(self):
        with patch("sys.argv", ["verify.py", "--results", str(RESULTS)]):
            verify.main()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for path in RESULTS.glob("*.json"):
                (folder / path.name).write_bytes(path.read_bytes())
            path = folder / "09_spb_offer_vs_contract.json"
            rows = json.loads(path.read_text(encoding="utf-8"))
            rows[0]["median_rub_m2"] += 1
            path.write_text(json.dumps(rows), encoding="utf-8")
            with patch("sys.argv", ["verify.py", "--results", str(folder)]):
                with self.assertRaises(AssertionError):
                    verify.main()


    def test_verify_rejects_different_benchmark_aggregates(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for path in RESULTS.glob("*.json"):
                (folder / path.name).write_bytes(path.read_bytes())
            path = folder / "14_benchmark_2_worker.json"
            results = json.loads(path.read_text(encoding="utf-8"))
            results["aggregation_sha256"] = "0" * 64
            path.write_text(json.dumps(results), encoding="utf-8")
            with patch("sys.argv", ["verify.py", "--results", str(folder)]):
                with self.assertRaisesRegex(AssertionError, "differ between worker counts"):
                    verify.main()
