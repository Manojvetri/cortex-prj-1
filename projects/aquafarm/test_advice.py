import unittest

from advice import estimate


class FieldTests(unittest.TestCase):
    def test_irrigation_and_yield(self):
        result = estimate(1000, 20, 25, 300, 2, 4000, 0.85)
        self.assertEqual(result.soil_status, "Below target")
        self.assertEqual(result.water_mm, 13)
        self.assertEqual(result.yield_kg, 340)

    def test_rain_covers_deficit(self):
        self.assertEqual(estimate(10, 20, 30, 100, 15, 100, 1).water_mm, 0)

    def test_invalid_moisture(self):
        with self.assertRaises(ValueError):
            estimate(10, -1, 30, 100, 15, 100, 1)
