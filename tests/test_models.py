import unittest

from sprice.models import Position, Robot, Task


class ModelValidationTests(unittest.TestCase):
    def test_position_rejects_bool_and_out_of_range_values(self):
        with self.assertRaises(ValueError):
            Position(True, 1)
        with self.assertRaises(ValueError):
            Position(100, 1)

    def test_robot_rejects_invalid_identifier_and_battery(self):
        with self.assertRaises(ValueError):
            Robot("bad id", Position(0, 0))
        with self.assertRaises(ValueError):
            Robot("R1", Position(0, 0), battery_percent=101)

    def test_task_rejects_invalid_priority_and_non_finite_payload(self):
        with self.assertRaises(ValueError):
            Task("T1", Position(0, 0), priority=11)
        with self.assertRaises(ValueError):
            Task("T2", Position(0, 0), payload=float("nan"))


if __name__ == "__main__":
    unittest.main()
