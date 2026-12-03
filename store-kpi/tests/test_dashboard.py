import unittest
from datetime import date, timedelta

from web.dashboard import build_store_dashboard
from pipeline.store import Store
from pipeline.kpi_value import KPIValue
from comparison.target import Target


class TestStoreDashboard(unittest.TestCase):

    def setUp(self):
        self.store = Store(
            "S001",
            "Mall",
            2500,
            "South",
            date(2025, 1, 1)
        )

        self.today = date(2026, 12, 3)
        self.yesterday = self.today - timedelta(days=1)

        self.targets = [
            Target("Mall", date(2026, 12, 1), "CONV", 0.5),
            Target("Mall", date(2026, 12, 1), "ATV", 30),
            Target("Mall", date(2026, 12, 1), "LABOUR", 20),
            Target("Mall", date(2026, 12, 1), "SHRINK", 2),
            Target("Mall", date(2026, 12, 1), "STOCK", 0.95),
            Target("Mall", date(2026, 12, 1), "SALES_SQFT", 25)
        ]

        self.kpi_values = []

        values = {
            "CONV": 0.4,
            "ATV": 25,
            "LABOUR": 24,
            "SHRINK": 1,
            "STOCK": 0.95,
            "SALES_SQFT": 20
        }

        for kpi_id, value in values.items():
            self.kpi_values.append(
                KPIValue(
                    "S001",
                    self.yesterday,
                    kpi_id,
                    1,
                    value,
                    "computed",
                    None
                )
            )

        # Add six earlier days for the seven-day trend.
        for days_ago in range(1, 7):
            business_date = self.yesterday - timedelta(days=days_ago)

            self.kpi_values.append(
                KPIValue(
                    "S001",
                    business_date,
                    "CONV",
                    1,
                    0.45,
                    "computed",
                    None
                )
            )

    def test_yesterday_summary(self):
        dashboard = build_store_dashboard(
            self.store,
            self.kpi_values,
            self.targets,
            self.today
        )

        self.assertEqual(
            dashboard["business_date"],
            self.yesterday
        )
        self.assertEqual(len(dashboard["kpis"]), 6)

    def test_seven_day_trend(self):
        dashboard = build_store_dashboard(
            self.store,
            self.kpi_values,
            self.targets,
            self.today
        )

        self.assertEqual(
            len(dashboard["seven_day_trends"]["CONV"]),
            7
        )

    def test_three_worst_kpis(self):
        dashboard = build_store_dashboard(
            self.store,
            self.kpi_values,
            self.targets,
            self.today
        )

        worst = dashboard["three_worst_kpis"]

        self.assertEqual(len(worst), 3)
        self.assertEqual(worst[0]["kpi_id"], "CONV")


if __name__ == "__main__":
    unittest.main()
