import unittest
from datetime import date, timedelta

from metrics.kpi_compute import compute_kpi_value, compute_store_kpis
from pipeline.store_daily_input import StoreDailyInput
from pipeline.store import Store
from catalogue.kpi_catalogue import KPI_CATALOGUE, add_kpi_version
from catalogue.kpi_definition import KPIDefinition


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
            {"pos": True, "footfall": True, "labour": True, "stock": True}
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

    def test_kpi_version_used_for_business_date(self):
        original_catalogue = KPI_CATALOGUE.copy()
        self.addCleanup(
            lambda: KPI_CATALOGUE.__setitem__(slice(None), original_catalogue)
        )
        add_kpi_version(
            KPIDefinition(
                "CONV", 2, "Conversion Rate",
                "transactions / (footfall - staff_visits)",
                "transactions", "footfall",
                "ratio", True, "Operations", date(2026, 4, 1)
            )
        )

        march_input = self.daily_input
        march_input.business_date = date(2026, 3, 31)

        march_results = compute_store_kpis(march_input, self.store)
        march_conv = next(
        item for item in march_results if item.kpi_id == "CONV"
        )

        self.assertEqual(march_conv.kpi_version, 1)

        april_input = StoreDailyInput(
            "S001", date(2026, 4, 1), 50000, 2000, 4000, 12000, 500, 1000, 950,
            {"pos": True, "footfall": True, "labour": True, "stock": True}
        )

        april_results = compute_store_kpis(april_input, self.store)
        april_conv = next(
            item for item in april_results if item.kpi_id == "CONV"
        )

        self.assertEqual(april_conv.kpi_version, 2)  

    def test_missing_source_flags(self):
        self.daily_input.completeness_flags = {
            "pos": True,
            "footfall": False,
            "labour": True,
            "stock": True
        }

        results = compute_store_kpis(self.daily_input, self.store)
        values = {item.kpi_id: item for item in results}

        self.assertIsNone(values["CONV"].value)
        self.assertEqual(values["CONV"].status, "missing")

        self.assertEqual(values["ATV"].value, 25.0)
        self.assertEqual(values["LABOUR"].value, 24.0)
        self.assertEqual(values["STOCK"].value, 0.95)

    def test_rejects_uncompleted_business_date(self):
        self.daily_input.business_date = date.today()

        with self.assertRaises(ValueError):
            compute_store_kpis(self.daily_input, self.store)

    def test_sales_per_sqft_uses_effective_area(self):
        self.store.selling_area_history = [
            (date(2025, 1, 1), 2500),
            (date(2026, 11, 30), 2000)
        ]

        results = compute_store_kpis(self.daily_input, self.store)
        sales_sqft = next(
            item for item in results
            if item.kpi_id == "SALES_SQFT"
        )

        self.assertEqual(sales_sqft.value, 25.0)

if __name__ == "__main__":
    unittest.main()