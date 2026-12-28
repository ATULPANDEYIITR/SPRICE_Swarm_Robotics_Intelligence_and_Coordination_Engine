import unittest
from concurrent.futures import ThreadPoolExecutor

from sprice.engine import SwarmEngine


class EngineConcurrencyTests(unittest.TestCase):
    def test_concurrent_steps_are_serialized_without_lost_ticks(self):
        engine = SwarmEngine(10, 10, obstacles=())
        worker_count = 8
        steps_per_worker = 20
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = [
                executor.submit(engine.step, 1)
                for _ in range(worker_count * steps_per_worker)
            ]
            for future in futures:
                future.result(timeout=5)

        snapshot = engine.snapshot()
        self.assertEqual(snapshot["tick"], worker_count * steps_per_worker)
        positions = [tuple(robot["position"].values()) for robot in snapshot["robots"]]
        self.assertEqual(len(positions), len(set(positions)))


if __name__ == "__main__":
    unittest.main()
