import unittest
from datetime import date
from types import SimpleNamespace

import numpy as np

from src.research.research import block_interval, housing_associations, rank, summarize_panel


class ResearchTests(unittest.TestCase):
    def test_panel_matches_geography_and_area_and_respects_each_period_threshold(self):
        earlier, recent = date(2025, 1, 1), date(2026, 1, 1)

        def cell(period, district, area, count, price):
            return SimpleNamespace(region=47, quarter=period, cad_district=district, locality="Город",
                                   area_bin=area, observations=count, median_rub_m2=price)

        cells = [
            cell(earlier, "47:01", 0, 13, 100),
            cell(recent, "47:01", 0, 20, 120),
            cell(earlier, "47:01", 1, 6, 200),
            cell(recent, "47:01", 1, 6, 180),
            cell(earlier, "47:02", 0, 10, 500),
            cell(recent, "47:03", 0, 10, 70),
        ]
        totals = [
            SimpleNamespace(region=47, quarter=earlier, observations=29, median_rub_m2=200),
            SimpleNamespace(region=47, quarter=recent, observations=36, median_rub_m2=120),
        ]
        rows = {r["minimum_in_both_periods"]: r for r in summarize_panel(cells, totals)}
        self.assertEqual(set(rows), {5, 10, 20})
        self.assertEqual(rows[5]["panel_change_pct"], 5)
        self.assertEqual(rows[10]["raw_change_pct"], -40)
        self.assertEqual(rows[10]["panel_change_pct"], 20)
        self.assertEqual(rows[10]["coverage_earlier_pct"], 44.83)
        self.assertEqual(rows[10]["coverage_recent_pct"], 55.56)
        self.assertEqual(rows[10]["cadastral_districts"], 1)
        self.assertIsNone(rows[10]["district_bootstrap_95_pct"])
        self.assertEqual(rows[20]["locality_area_cells"], 0)
        self.assertIsNone(rows[20]["panel_change_pct"])

    def test_bootstrap_limits_and_tied_ranks(self):
        groups = [np.array([3, 5]) for _ in range(5)]
        self.assertIsNone(block_interval(groups[:4], np.median))
        self.assertEqual(block_interval(groups, np.median), [4.0, 4.0])
        np.testing.assert_array_equal(rank([10, 5, 10, 20]), [1.5, 0.0, 1.5, 3.0])

    def test_housing_uses_within_district_ranks_and_excludes_constant_groups(self):
        rows = []
        for district, size, base in ((1, 5, 1_000), (2, 5, 100), (3, 4, 500)):
            for i in range(size):
                rows.append(dict(region=47, cad_quarter=f"47:{district:02}:{i + 1}",
                                 median_rub_m2=base + 10 * i, median_building_year=1980 + i,
                                 average_reported_deterioration=50 - 5 * i))
        for i in range(5):
            rows.append(dict(region=47, cad_quarter=f"47:04:{i + 1}", median_rub_m2=500,
                             median_building_year=1990, average_reported_deterioration=None))
        year, wear, missing, _ = housing_associations(rows)
        self.assertEqual((year["complete_blocks"], year["analyzed_blocks"], year["cadastral_districts"]), (19, 10, 2))
        self.assertEqual(year["within_district_rank_correlation"], 1)
        self.assertEqual((wear["complete_blocks"], wear["analyzed_blocks"]), (14, 10))
        self.assertEqual(wear["within_district_rank_correlation"], -1)
        self.assertIsNone(missing["within_district_rank_correlation"])
