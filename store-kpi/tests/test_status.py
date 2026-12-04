import unittest

from metrics.status import calculate_attainment, get_target_status


class TestTargetStatus(unittest.TestCase):

    def test_higher_is_better(self):
        result = calculate_attainment(97, 100, True)
        self.assertEqual(result, 97.0)

    def test_lower_is_better(self):
        result = calculate_attainment(13.2, 12, False)
        self.assertAlmostEqual(result, 90.91, places=2)

    def test_on_track(self):
        self.assertEqual(get_target_status(98), "on_track")

    def test_watch(self):
        self.assertEqual(get_target_status(95), "watch")

    def test_watch_at_lower_boundary(self):
        self.assertEqual(get_target_status(90), "watch")

    def test_watch_at_upper_boundary(self):
        self.assertEqual(get_target_status(97.99), "watch")

    def test_below_target_just_under_90(self):
        self.assertEqual(get_target_status(89.99), "below_target")

    def test_below_target(self):
        self.assertEqual(get_target_status(85), "below_target")

    def test_missing(self):
        self.assertEqual(get_target_status(None), "missing")

    def test_zero_target(self):
        self.assertIsNone(calculate_attainment(50, 0, True))


if __name__ == "__main__":
    unittest.main()