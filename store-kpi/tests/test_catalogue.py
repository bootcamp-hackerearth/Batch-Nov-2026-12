import unittest
from datetime import date

from catalogue.kpi_definition import KPIDefinition
from catalogue.kpi_catalogue import (KPI_CATALOGUE, get_kpi_definition, add_kpi_version)


class TestKPICatalogue(unittest.TestCase):

    def test_existing_version_is_returned(self):
        definition = get_kpi_definition("CONV", date(2026, 2, 1))
        self.assertIsNotNone(definition)
        self.assertEqual(definition.version, 1)

    def test_no_version_before_effective_date(self):
        definition = get_kpi_definition("CONV", date(2025, 12, 31))
        self.assertIsNone(definition)

    def test_new_version_preserves_old_version(self):
        new_definition = KPIDefinition(
        "CONV", 2, "Conversion Rate",
        "transactions / (footfall - staff_visits)",
        "transactions", "footfall",
        "ratio", True, "Operations", date(2026, 4, 1)
    )

        original_catalogue = KPI_CATALOGUE.copy()
        self.addCleanup(
            lambda: KPI_CATALOGUE.__setitem__(slice(None), original_catalogue)
        )

        add_kpi_version(new_definition)

        old_version = get_kpi_definition("CONV", date(2026, 3, 1))
        new_version = get_kpi_definition("CONV", date(2026, 4, 1))

        self.assertEqual(old_version.version, 1)
        self.assertEqual(new_version.version, 2)
        self.assertEqual(len([
            item for item in KPI_CATALOGUE
            if item.kpi_id == "CONV"
        ]), 2)


if __name__ == "__main__":
    unittest.main()