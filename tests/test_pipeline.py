import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pyspark.sql import SparkSession

from src.benchmark import benchmark
from src.etl.analyze import INPUTS, analyze
from src.research import research


def write_input(folder, name, columns, rows):
    filename, delimiter, _ = INPUTS[name]
    with (folder / filename).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, delimiter=delimiter)
        writer.writerow(columns)
        writer.writerows(rows)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.spark = (
            SparkSession.builder.master("local[2]")
            .appName("Housing pipeline test")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "2")
            .getOrCreate()
        )
        self.spark.sparkContext.setLogLevel("ERROR")

    def tearDown(self):
        self.spark.stop()

    def test_csv_to_vitrines_and_parquet(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            stage = folder / "dkp.parquet"

            def deal(price, *, block="78:01:123", count=1, currency="рубль", area=50):
                return (78, "2025-01-01", "ДКП", count, "Помещения", "Жилое",
                        currency, "Район", "г. Санкт-Петербург", block, area, price)

            # 31 matched sales at 100k/m²; 10 unmatched sales at 200k/m².
            deals = [deal(5_000_000)] * 31 + [deal(10_000_000, block="78:02:124")] * 10
            deals.extend([
                deal(99_000_000, count=2),
                deal(5_000_000, currency="доллар"),
                deal(5_000_000, area=0),
            ])
            write_input(folder, "deals", [
                "region_code", "period_start_date", "doc_type", "number", "realestate_type_code",
                "purpose_code", "currency", "district", "city", "quarter_cad_number",
                "area", "deal_price",
            ], deals)
            write_input(folder, "housing", [
                "region_name", "house_type", "condition", "gisgkh_guid",
                "cadastral_number", "building_year", "deterioration",
            ], [
                ("Санкт-Петербург", "Многоквартирный", "Исправный", "a", "78:01:123:1", 2000, 20),
                ("Санкт-Петербург", "Многоквартирный", "Исправный", "a", "78:01:123:1", 2000, 20),
                ("Санкт-Петербург", "Многоквартирный", "Аварийный", "b", "78:01:123:2", 1980, 40),
            ])
            months = repr([f"2025-{month:02}" for month in range(1, 13)])
            write_input(folder, "cian", [
                "city_name", "category", "months", "prices_50_meter",
            ], [
                ("Saint Petersburg", "flat sale", months, 120_000),
                ("Moscow", "flat sale", months, 180_000),
            ])

            with self.assertRaisesRegex(ValueError, "expected 1330536491 bytes"):
                analyze(self.spark, folder, folder, allow_sample=False)
            analyze(self.spark, folder, folder, allow_sample=True, staged_deals=stage)

            def rows(name):
                return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))

            audit, = rows("01_quality")
            self.assertEqual((audit["all_rows"], audit["usable_dkp_rows"], audit["grouped_rows"]), (44, 41, 1))
            self.assertEqual((audit["dkp_invalid_area"], audit["dkp_other_or_missing_currency"]), (1, 1))
            self.assertEqual(self.spark.read.parquet(str(stage)).count(), 41)
            region, = rows("02_quarterly_regions")
            self.assertEqual((region["observations"], region["median_rub_m2"]), (41, 100_000))
            city, = rows("03_northwest_cities")
            self.assertEqual((city["city_key"], city["observations"]), ("санкт-петербург", 31))
            coverage, = rows("06_join_coverage")
            self.assertEqual((coverage["price_blocks"], coverage["matched_blocks"]), (2, 1))
            self.assertEqual((coverage["dkp_observations"], coverage["matched_dkp_observations"]), (41, 31))
            housing, = rows("07_focus_blocks")
            self.assertEqual((housing["cad_quarter"], housing["buildings"]), ("78:01:123", 2))
            self.assertEqual((housing["emergency_buildings"], housing["average_reported_deterioration"]), (1, 30))
            sources = {row["city_name"]: row for row in rows("18_city_source_comparison")}
            self.assertEqual(sources["Saint Petersburg"]["relative_difference_pct"], 20.0)
            self.assertIsNone(sources["Moscow"]["relative_difference_pct"])
            flags, = rows("19_statistical_price_flags")
            self.assertEqual((flags["observations"], flags["tukey_flagged"]), (41, 10))

            benchmark_output = folder / "benchmark.json"
            with patch.object(self.spark, "stop"), patch(
                "sys.argv", ["benchmark.py", "--deals", str(stage), "--output", str(benchmark_output)]
            ):
                benchmark.main()
            measured = json.loads(benchmark_output.read_text(encoding="utf-8"))
            self.assertEqual((measured["observations"], measured["groups"]), (41, 2))
            self.assertEqual(len(measured["runs_seconds"]), 3)
            self.assertTrue(measured["fresh_aggregation_each_trial"])
            expected_groups = [[78, "2025-01-01", "78:01:123", 31, 310_000_000],
                               [78, "2025-01-01", "78:02:124", 10, 200_000_000]]
            digest = hashlib.sha256(json.dumps(expected_groups, separators=(",", ":")).encode()).hexdigest()
            self.assertEqual(measured["aggregation_sha256"], digest)

            with patch("sys.argv", ["research.py", "--deals", str(stage), "--results", str(folder)]):
                research.main()
            self.assertEqual(rows("16_national_quarterly"), [
                {"quarter": "2025-01-01", "observations": 41, "median_rub_m2": 100_000},
            ])
            self.assertEqual(rows("11_matched_panel"), [])
