import unittest
from datetime import date, timedelta

from pipeline.load import DailyPipeline, get_previous_business_date


class TestDailyPipeline(unittest.TestCase):

    def setUp(self):
        self.pipeline = DailyPipeline(
            pos_loader=lambda d: {"sales": 5000, "transactions": 50},
            footfall_loader=lambda d: {"count": 200},
            labour_loader=lambda d: {"hours": 40, "cost": 1200},
            stock_loader=lambda d: {"in_stock_skus": 80}
        )

    def test_previous_business_date(self):
        current_date = date(2026, 12, 2)
        expected_date = date(2026, 12, 1)

        self.assertEqual(
            get_previous_business_date(current_date),
            expected_date
        )

    def test_load_data(self):
        data = self.pipeline.load_data(date(2026, 12, 1))

        self.assertEqual(data["business_date"], date(2026, 12, 1))
        self.assertIn("pos", data)
        self.assertIn("footfall", data)
        self.assertIn("labour", data)
        self.assertIn("stock", data)

    def test_complete_data_status(self):
        data = self.pipeline.load_data(date(2026, 12, 1))
        completeness = self.pipeline.check_completeness(data)

        self.assertTrue(all(completeness.values()))
        self.assertEqual(
            self.pipeline.get_run_status(completeness),
            "complete"
        )

    def test_missing_data_status(self):
        pipeline_with_missing_data = DailyPipeline(
            pos_loader=lambda d: {"sales": 5000},
            footfall_loader=lambda d: None,
            labour_loader=lambda d: {"cost": 1200},
            stock_loader=lambda d: {"in_stock_skus": 80}
        )

        data = pipeline_with_missing_data.load_data(date(2026, 12, 1))
        completeness = pipeline_with_missing_data.check_completeness(data)

        self.assertFalse(completeness["footfall"])
        self.assertEqual(
            pipeline_with_missing_data.get_run_status(completeness),
            "complete_with_gaps"
        )


if __name__ == "__main__":
    unittest.main()