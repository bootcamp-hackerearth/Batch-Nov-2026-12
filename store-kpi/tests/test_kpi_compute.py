import unittest
from datetime import date

from metrics.kpi_compute import compute_kpi_value, compute_store_kpis
from pipeline.store_daily_input import StoreDailyInput
from pipeline.store import Store


class TestKPICompute(unittest.TestCase):

    def setUp(self):
        self.daily_input = StoreDailyInput(
            "S001",
            date(2026, 11, 30),
            50000,
            2000,
            4000,
            12000,
            500,
            1000,
            950,
            {}
        )

        self.store = Store(
            "S001",
            "Mall",
            2500,
            "South",
            date(2025, 1, 1)
        )

    def test_compute_kpi_value(self):
        self.assertEqual(compute_kpi_value(400, 1000), 0.4)
        self.assertEqual(compute_kpi_value(50000, 400000, 100), 12.5)

    def test_all_kpis(self):
        results = compute_store_kpis(self.daily_input, self.store)

        values = {item.kpi_id: item.value for item in results}

        expected = {
            "CONV": 0.5,
            "ATV": 25.0,
            "LABOUR": 24.0,
            "SHRINK": 1.0,
            "STOCK": 0.95,
            "SALES_SQFT": 20.0
        }

        self.assertEqual(values, expected)

    def test_missing_input(self):
        self.daily_input.footfall = None

        results = compute_store_kpis(self.daily_input, self.store)

        values = {item.kpi_id: item for item in results}

        self.assertIsNone(values["CONV"].value)
        self.assertEqual(values["CONV"].status, "missing")

        # Other KPIs should still be computed.
        self.assertEqual(values["ATV"].value, 25.0)


if __name__ == "__main__":
    unittest.main()