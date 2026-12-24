import unittest

from sprice.engine import SwarmEngine, create_demo_engine
from sprice.models import Position, Robot, RobotStatus, Task, TaskStatus


class EngineTests(unittest.TestCase):
    def test_demo_scenario_has_expected_initial_state(self):
        snapshot = create_demo_engine().snapshot()
        self.assertEqual(snapshot["metrics"]["robot_count"], 3)
        self.assertEqual(snapshot["metrics"]["pending_tasks"], 4)
        self.assertEqual(snapshot["tick"], 0)

    def test_robot_completes_reachable_task_and_consumes_energy(self):
        engine = SwarmEngine(6, 6, obstacles=())
        robot = Robot("R1", Position(0, 0), battery_percent=80)
        task = Task("T1", Position(3, 2), priority=9)
        engine.add_robot(robot)
        engine.add_task(task)
        result = engine.step(8)
        self.assertEqual(engine.tasks["T1"].status, TaskStatus.COMPLETED)
        self.assertEqual(engine.robots["R1"].position, Position(3, 2))
        self.assertEqual(engine.robots["R1"].status, RobotStatus.IDLE)
        self.assertEqual(engine.robots["R1"].battery_percent, 74.5)
        self.assertEqual(result["metrics"]["completed_tasks"], 1)

    def test_payload_and_energy_constraints_leave_task_pending(self):
        engine = SwarmEngine(5, 5, obstacles=())
        engine.add_robot(Robot("R1", Position(0, 0), battery_percent=14, max_payload=1))
        engine.add_task(Task("HEAVY", Position(4, 4), payload=2, priority=10))
        engine.add_task(Task("FAR", Position(4, 0), payload=1, priority=9))
        engine.step()
        self.assertEqual(engine.tasks["HEAVY"].status, TaskStatus.PENDING)
        self.assertEqual(engine.tasks["FAR"].status, TaskStatus.PENDING)

    def test_robots_never_share_a_cell(self):
        engine = SwarmEngine(7, 5, obstacles=())
        engine.add_robot(Robot("R1", Position(0, 1)))
        engine.add_robot(Robot("R2", Position(6, 3)))
        engine.add_task(Task("T1", Position(5, 1), priority=8))
        engine.add_task(Task("T2", Position(1, 3), priority=7))
        for _ in range(12):
            snapshot = engine.step()
            positions = [tuple(robot["position"].values()) for robot in snapshot["robots"]]
            self.assertEqual(len(positions), len(set(positions)))

    def test_add_rejects_duplicate_and_blocked_robots(self):
        engine = SwarmEngine(4, 4, obstacles={Position(2, 2)})
        engine.add_robot(Robot("R1", Position(0, 0)))
        with self.assertRaises(ValueError):
            engine.add_robot(Robot("R1", Position(1, 0)))
        with self.assertRaises(ValueError):
            engine.add_robot(Robot("R2", Position(2, 2)))

    def test_engine_rejects_non_finite_energy_configuration(self):
        with self.assertRaises(ValueError):
            SwarmEngine(4, 4, obstacles=(), move_energy_cost=float("nan"))
        with self.assertRaises(ValueError):
            SwarmEngine(4, 4, obstacles=(), reserve_battery=101)

    def test_reset_restores_demo(self):
        engine = create_demo_engine()
        engine.step(3)
        snapshot = engine.reset_demo()
        self.assertEqual(snapshot["tick"], 0)
        self.assertEqual(snapshot["metrics"]["robot_count"], 3)
        self.assertEqual(snapshot["metrics"]["pending_tasks"], 4)


if __name__ == "__main__":
    unittest.main()
