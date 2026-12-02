import unittest

from metrics.kpi_compute import compute_kpi_value, compute_store_kpis


class TestKPICompute(unittest.TestCase):

    def test_compute_kpi_value(self):
        self.assertEqual(compute_kpi_value(400, 1000), 0.4)
        self.assertEqual(compute_kpi_value(50000, 400000, 100), 12.5)

    def test_missing_input(self):
        result = compute_store_kpis(
            50000, 2000, None, 12000, 500, 1000, 950, 2500
        )
        self.assertIsNone(result)

    def test_zero_denominator(self):
        result = compute_store_kpis(
            50000, 0, 4000, 12000, 500, 1000, 950, 2500
        )
        self.assertIsNone(result["avg_transaction_value"])
        self.assertEqual(result["conversion_rate"], 0.0)

    def test_all_kpis(self):
        result = compute_store_kpis(
            50000, 2000, 4000, 12000, 500, 1000, 950, 2500
        )

        expected = {
            "conversion_rate": 0.5,
            "avg_transaction_value": 25.0,
            "labour_pct": 24.0,
            "shrink_pct": 1.0,
            "in_stock_rate": 0.95,
            "sales_per_sqft": 20.0
        }

        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()