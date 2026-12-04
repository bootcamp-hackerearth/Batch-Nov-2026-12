import unittest

from comparison.fair import calculate_format_index


class TestFairComparison(unittest.TestCase):

    def test_format_index(self):
        result = calculate_format_index(
            500,
            [300, 400, 400, 500, 600]
        )
        self.assertEqual(result, 125.0)

    def test_insufficient_stores(self):
        with self.assertRaises(ValueError):
            calculate_format_index(500, [400, 450])

    def test_zero_median(self):
        result = calculate_format_index(500, [0, 0, 0])
        self.assertIsNone(result)

    def test_missing_store_value(self):
        result = calculate_format_index(None, [300, 400, 500])
        self.assertIsNone(result)

    def test_three_stores_with_one_missing_kpi_value(self):
        result = calculate_format_index(500, [300, None, 500], format_store_count=3)
        self.assertEqual(result, 125.0)

    def test_insufficient_actual_store_count(self):
        with self.assertRaises(ValueError):
            calculate_format_index(500, [300, 400, 500], format_store_count=2)


if __name__ == "__main__":
    unittest.main()