import unittest

from sprice.analytics import build_analytics
from sprice.engine import create_demo_engine


class AnalyticsTests(unittest.TestCase):
    def test_demo_snapshot_produces_consistent_fleet_and_mission_metrics(self):
        analytics = build_analytics(create_demo_engine().snapshot())
        self.assertEqual(analytics["schema_version"], 1)
        self.assertEqual(analytics["fleet"]["robot_count"], 3)
        self.assertEqual(analytics["missions"]["total"], 4)
        self.assertEqual(analytics["missions"]["pending"], 4)
        self.assertGreaterEqual(analytics["events"]["window_size"], 1)

    def test_empty_snapshot_has_zero_safe_rates(self):
        analytics = build_analytics({"robots": [], "tasks": [], "recent_events": [], "tick": 0})
        self.assertEqual(analytics["fleet"]["utilization_percent"], 0.0)
        self.assertEqual(analytics["missions"]["completion_percent"], 0.0)

    def test_invalid_snapshot_collection_is_rejected(self):
        with self.assertRaises(ValueError):
            build_analytics({"robots": "not-a-list", "tasks": [], "recent_events": []})


if __name__ == "__main__":
    unittest.main()
