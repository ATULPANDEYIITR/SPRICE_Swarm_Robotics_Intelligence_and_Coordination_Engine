"""Priority-aware, deterministic task allocation for a heterogeneous robot fleet."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from .models import Position, Robot, RobotStatus, Task, TaskStatus
from .planner import astar


def allocate_tasks(
    robots: Sequence[Robot],
    tasks: Sequence[Task],
    width: int,
    height: int,
    obstacles: Iterable[Position],
    *,
    move_energy_cost: float = 1.0,
    service_energy_cost: float = 0.5,
    reserve_battery: float = 10.0,
) -> list[tuple[str, str, list[Position]]]:
    """Build one-to-one assignments, considering priority, route, capacity and energy.

    Tasks are considered by descending priority and stable ID. Each task is assigned
    to the feasible idle robot with the shortest safe route; ties use remaining
    battery and robot ID. An assignment is skipped if it would consume the reserve.
    """
    assignments: list[tuple[str, str, list[Position]]] = []
    available = {robot.id: robot for robot in robots if robot.status == RobotStatus.IDLE and robot.current_task_id is None}
    static_obstacles = set(obstacles)

    for task in sorted((item for item in tasks if item.status == TaskStatus.PENDING), key=lambda item: (-item.priority, item.id)):
        candidates: list[tuple[int, float, str, list[Position]]] = []
        for robot in available.values():
            if task.payload > robot.max_payload:
                continue
            dynamic_obstacles = static_obstacles | {
                other.position for other in robots if other.id != robot.id and other.status != RobotStatus.OFFLINE
            }
            route = astar(robot.position, task.position, width, height, dynamic_obstacles)
            if route is None:
                continue
            required_energy = len(route) * move_energy_cost + service_energy_cost
            if robot.battery_percent - required_energy < reserve_battery:
                continue
            candidates.append((len(route), -robot.battery_percent, robot.id, route))
        if not candidates:
            continue
        _, _, robot_id, route = min(candidates, key=lambda item: (item[0], item[1], item[2]))
        assignments.append((robot_id, task.id, route))
        del available[robot_id]
    return assignments
