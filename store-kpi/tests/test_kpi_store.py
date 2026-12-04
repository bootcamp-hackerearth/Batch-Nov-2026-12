import unittest
from datetime import date, datetime, timezone

from pipeline.kpi_value import KPIValue
from pipeline.kpi_store import KPIStore


class TestKPIStore(unittest.TestCase):

    def test_restatement_preserves_old_version(self):
        store = KPIStore()

        old_record = KPIValue(
            "S001", date(2026, 3, 31), "CONV",
            1, 0.50, "computed",
            datetime.now(timezone.utc)
        )

        new_record = KPIValue(
            "S001", date(2026, 3, 31), "CONV",
            2, 0.55, "computed",
            datetime.now(timezone.utc)
        )

        store.add_records([old_record])
        store.add_records([new_record])

        records = store.get_records(
            store_id="S001",
            business_date=date(2026, 3, 31),
            kpi_id="CONV"
        )

        self.assertEqual(len(records), 2)
        self.assertEqual(
            [record.kpi_version for record in records],
            [1, 2]
        )


if __name__ == "__main__":
    unittest.main()