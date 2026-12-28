"""Deterministic fleet and mission analytics derived from an engine snapshot."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from typing import Any


def _records(snapshot: Mapping[str, Any], key: str) -> list[dict[str, Any]]:
    value = snapshot.get(key, [])
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"snapshot field '{key}' must be a list of objects.")
    return value


def build_analytics(snapshot: Mapping[str, Any]) -> dict[str, object]:
    """Build a versioned analytics view without mutating simulation state."""
    if not isinstance(snapshot, Mapping):
        raise ValueError("snapshot must be a mapping.")

    robots = _records(snapshot, "robots")
    tasks = _records(snapshot, "tasks")
    events = _records(snapshot, "recent_events")

    robot_status = Counter(str(robot.get("status", "unknown")) for robot in robots)
    task_status = Counter(str(task.get("status", "unknown")) for task in tasks)
    battery_bands = Counter()
    batteries: list[float] = []
    for robot in robots:
        try:
            battery = float(robot.get("battery_percent", 0))
        except (TypeError, ValueError):
            battery = 0.0
        battery = min(100.0, max(0.0, battery))
        batteries.append(battery)
        if battery < 20:
            battery_bands["critical"] += 1
        elif battery < 50:
            battery_bands["low"] += 1
        else:
            battery_bands["normal"] += 1

    priority_bands = Counter()
    for task in tasks:
        try:
            priority = int(task.get("priority", 0))
        except (TypeError, ValueError):
            priority = 0
        if priority >= 8:
            priority_bands["critical"] += 1
        elif priority >= 6:
            priority_bands["high"] += 1
        elif priority >= 4:
            priority_bands["normal"] += 1
        else:
            priority_bands["low"] += 1

    completed = task_status["completed"]
    active = robot_status["to_task"]
    robot_count = len(robots)
    task_count = len(tasks)
    return {
        "schema_version": 1,
        "tick": snapshot.get("tick", 0),
        "fleet": {
            "robot_count": robot_count,
            "active_robots": active,
            "idle_robots": robot_status["idle"],
            "low_battery_robots": robot_status["low_battery"],
            "offline_robots": robot_status["offline"],
            "utilization_percent": round(active / robot_count * 100, 1) if robot_count else 0.0,
            "average_battery_percent": round(sum(batteries) / len(batteries), 1) if batteries else 0.0,
            "battery_bands": {key: battery_bands[key] for key in ("critical", "low", "normal")},
        },
        "missions": {
            "total": task_count,
            "pending": task_status["pending"],
            "assigned": task_status["assigned"],
            "completed": completed,
            "cancelled": task_status["cancelled"],
            "completion_percent": round(completed / task_count * 100, 1) if task_count else 0.0,
            "priority_bands": {key: priority_bands[key] for key in ("critical", "high", "normal", "low")},
        },
        "events": {
            "window_size": len(events),
            "by_type": dict(sorted(Counter(str(event.get("type", "unknown")) for event in events).items())),
        },
    }
