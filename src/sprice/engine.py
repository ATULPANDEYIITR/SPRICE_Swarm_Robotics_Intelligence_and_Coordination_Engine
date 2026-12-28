"""Thread-safe deterministic swarm simulation engine."""

from __future__ import annotations

from collections import deque
from threading import RLock
from collections.abc import Iterable

from .allocator import allocate_tasks
from .models import Position, Robot, RobotStatus, Task, TaskStatus, validate_number

DEMO_WIDTH = 16
DEMO_HEIGHT = 10
DEMO_OBSTACLES = tuple(
    [Position(7, y) for y in range(DEMO_HEIGHT) if y != 4]
    + [Position(3, 5), Position(4, 5), Position(5, 5), Position(4, 6)]
)


class SwarmEngine:
    """Owns the world state and advances robots through collision-safe simulation ticks."""

    def __init__(
        self,
        width: int = DEMO_WIDTH,
        height: int = DEMO_HEIGHT,
        obstacles: Iterable[Position] = DEMO_OBSTACLES,
        *,
        move_energy_cost: float = 1.0,
        service_energy_cost: float = 0.5,
        reserve_battery: float = 10.0,
    ) -> None:
        if isinstance(width, bool) or not isinstance(width, int) or not 2 <= width <= 100:
            raise ValueError("width must be an integer between 2 and 100.")
        if isinstance(height, bool) or not isinstance(height, int) or not 2 <= height <= 100:
            raise ValueError("height must be an integer between 2 and 100.")
        self.width = width
        self.height = height
        self.obstacles = set(obstacles)
        if any(not self._in_bounds(point) for point in self.obstacles):
            raise ValueError("all obstacles must be inside the grid.")
        self.move_energy_cost = validate_number(move_energy_cost, "move_energy_cost", 0.000001, 1000)
        self.service_energy_cost = validate_number(service_energy_cost, "service_energy_cost", 0, 1000)
        self.reserve_battery = validate_number(reserve_battery, "reserve_battery", 0, 100)
        self.robots: dict[str, Robot] = {}
        self.tasks: dict[str, Task] = {}
        self.tick = 0
        self._events: deque[dict[str, object]] = deque(maxlen=100)
        self._lock = RLock()

    def _in_bounds(self, point: Position) -> bool:
        return 0 <= point.x < self.width and 0 <= point.y < self.height

    def add_robot(self, robot: Robot) -> None:
        with self._lock:
            if robot.id in self.robots:
                raise ValueError(f"robot '{robot.id}' already exists.")
            if not self._in_bounds(robot.position) or robot.position in self.obstacles:
                raise ValueError("robot position must be a free cell inside the grid.")
            if any(existing.position == robot.position for existing in self.robots.values()):
                raise ValueError("another robot already occupies that cell.")
            if robot.battery_percent <= self.reserve_battery:
                robot.status = RobotStatus.LOW_BATTERY
            self.robots[robot.id] = robot
            self._event("robot_added", f"Robot {robot.id} joined the fleet.")

    def add_task(self, task: Task) -> None:
        with self._lock:
            if task.id in self.tasks:
                raise ValueError(f"task '{task.id}' already exists.")
            if not self._in_bounds(task.position) or task.position in self.obstacles:
                raise ValueError("task position must be a free cell inside the grid.")
            if any(
                existing.position == task.position
                and existing.status not in (TaskStatus.COMPLETED, TaskStatus.CANCELLED)
                for existing in self.tasks.values()
            ):
                raise ValueError("an active task already exists at that cell.")
            self.tasks[task.id] = task
            self._event("task_created", f"Task {task.id} entered the queue.")

    def cancel_task(self, task_id: str) -> dict[str, object]:
        """Cancel a pending or assigned task and release its robot atomically."""
        with self._lock:
            task = self.tasks.get(task_id)
            if task is None:
                raise LookupError(f"task '{task_id}' was not found.")
            if task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
                raise ValueError(f"task '{task_id}' is already in a terminal state.")

            if task.assigned_robot_id is not None:
                robot = self.robots.get(task.assigned_robot_id)
                if robot is not None and robot.current_task_id == task.id:
                    robot.current_task_id = None
                    robot.path.clear()
                    robot.status = (
                        RobotStatus.LOW_BATTERY
                        if robot.battery_percent <= self.reserve_battery
                        else RobotStatus.IDLE
                    )

            task.status = TaskStatus.CANCELLED
            task.assigned_robot_id = None
            self._event("task_cancelled", f"Task {task.id} was cancelled.")
            return task.as_dict()

    def _event(self, kind: str, message: str) -> None:
        self._events.append({"tick": self.tick, "type": kind, "message": message})

    def recent_events(self, limit: int = 20) -> list[dict[str, object]]:
        """Return the newest bounded event window in chronological order."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be an integer between 1 and 100.")
        with self._lock:
            return list(self._events)[-limit:]

    def _assign(self) -> None:
        assignments = allocate_tasks(
            list(self.robots.values()),
            list(self.tasks.values()),
            self.width,
            self.height,
            self.obstacles,
            move_energy_cost=self.move_energy_cost,
            service_energy_cost=self.service_energy_cost,
            reserve_battery=self.reserve_battery,
        )
        for robot_id, task_id, route in assignments:
            robot = self.robots[robot_id]
            task = self.tasks[task_id]
            robot.status = RobotStatus.TO_TASK
            robot.current_task_id = task_id
            robot.path = route
            task.status = TaskStatus.ASSIGNED
            task.assigned_robot_id = robot_id
            self._event("task_assigned", f"Task {task_id} assigned to robot {robot_id} ({len(route)} steps).")

    def _complete(self, robot: Robot, task: Task) -> None:
        robot.battery_percent = max(0.0, robot.battery_percent - self.service_energy_cost)
        task.status = TaskStatus.COMPLETED
        task.assigned_robot_id = None
        robot.current_task_id = None
        robot.path.clear()
        robot.status = RobotStatus.LOW_BATTERY if robot.battery_percent <= self.reserve_battery else RobotStatus.IDLE
        self._event("task_completed", f"Robot {robot.id} completed task {task.id}.")

    def step(self, steps: int = 1) -> dict[str, object]:
        if isinstance(steps, bool) or not isinstance(steps, int) or not 1 <= steps <= 100:
            raise ValueError("steps must be an integer between 1 and 100.")
        with self._lock:
            for _ in range(steps):
                self._assign()
                occupied = {robot.position for robot in self.robots.values() if robot.status != RobotStatus.OFFLINE}
                reserved: set[Position] = set()
                for robot in sorted(self.robots.values(), key=lambda item: item.id):
                    if robot.status != RobotStatus.TO_TASK or robot.current_task_id is None:
                        continue
                    task = self.tasks.get(robot.current_task_id)
                    if task is None:
                        robot.current_task_id = None
                        robot.path.clear()
                        robot.status = RobotStatus.IDLE
                        continue
                    if not robot.path:
                        if robot.position == task.position:
                            self._complete(robot, task)
                        continue
                    next_position = robot.path[0]
                    if next_position in occupied or next_position in reserved:
                        continue
                    old_position = robot.position
                    robot.position = next_position
                    robot.path.pop(0)
                    robot.battery_percent = max(0.0, robot.battery_percent - self.move_energy_cost)
                    reserved.add(next_position)
                    self._event("robot_moved", f"Robot {robot.id} moved from ({old_position.x}, {old_position.y}) to ({next_position.x}, {next_position.y}).")
                    if robot.position == task.position and not robot.path:
                        self._complete(robot, task)
                    elif robot.battery_percent <= self.reserve_battery and robot.path:
                        # This should be prevented by allocation's energy estimate; fail safely if costs change.
                        task.status = TaskStatus.PENDING
                        task.assigned_robot_id = None
                        robot.current_task_id = None
                        robot.path.clear()
                        robot.status = RobotStatus.LOW_BATTERY
                        self._event("task_deferred", f"Robot {robot.id} reached its reserve before task {task.id}.")
                self.tick += 1
            return self.snapshot()

    def reset_demo(self) -> dict[str, object]:
        """Reset to the deterministic demonstration scenario."""
        with self._lock:
            self.robots.clear()
            self.tasks.clear()
            self.tick = 0
            self._events.clear()
            self.obstacles = set(DEMO_OBSTACLES)
            self.width = DEMO_WIDTH
            self.height = DEMO_HEIGHT
            for robot in (
                Robot("R-01", Position(1, 1), battery_percent=98, max_payload=5),
                Robot("R-02", Position(1, 8), battery_percent=91, max_payload=8),
                Robot("R-03", Position(13, 1), battery_percent=86, max_payload=3),
            ):
                self.add_robot(robot)
            for task in (
                Task("T-101", Position(12, 7), payload=2, priority=9),
                Task("T-102", Position(14, 8), payload=1, priority=7),
                Task("T-103", Position(9, 1), payload=2, priority=6),
                Task("T-104", Position(9, 7), payload=4, priority=5),
            ):
                self.add_task(task)
            self._event("scenario_reset", "Demonstration scenario restored.")
            return self.snapshot()

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            completed = sum(task.status == TaskStatus.COMPLETED for task in self.tasks.values())
            active = sum(robot.status == RobotStatus.TO_TASK for robot in self.robots.values())
            pending = sum(task.status == TaskStatus.PENDING for task in self.tasks.values())
            return {
                "tick": self.tick,
                "grid": {
                    "width": self.width,
                    "height": self.height,
                    "obstacles": [point.as_dict() for point in sorted(self.obstacles)],
                },
                "robots": [robot.as_dict() for robot in sorted(self.robots.values(), key=lambda item: item.id)],
                "tasks": [task.as_dict() for task in sorted(self.tasks.values(), key=lambda item: item.id)],
                "metrics": {
                    "robot_count": len(self.robots),
                    "active_robots": active,
                    "pending_tasks": pending,
                    "completed_tasks": completed,
                    "average_battery": round(sum(robot.battery_percent for robot in self.robots.values()) / len(self.robots), 1) if self.robots else 0,
                },
                "recent_events": list(self._events)[-20:],
            }


def create_demo_engine() -> SwarmEngine:
    engine = SwarmEngine()
    engine.reset_demo()
    return engine
