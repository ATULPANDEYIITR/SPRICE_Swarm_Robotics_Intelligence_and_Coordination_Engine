"""Validated domain models for the SPRICE simulator."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from enum import StrEnum

_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class RobotStatus(StrEnum):
    IDLE = "idle"
    TO_TASK = "to_task"
    LOW_BATTERY = "low_battery"
    OFFLINE = "offline"


class TaskStatus(StrEnum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


def validate_identifier(value: str, field_name: str = "id") -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"{field_name} must be 1-64 letters, digits, dots, underscores, or hyphens.")
    return value


def validate_number(value: float, field_name: str, minimum: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a number.")
    number = float(value)
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise ValueError(f"{field_name} must be between {minimum:g} and {maximum:g}.")
    return number


@dataclass(frozen=True, slots=True, order=True)
class Position:
    x: int
    y: int

    def __post_init__(self) -> None:
        for name, value in (("x", self.x), ("y", self.y)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"position {name} must be an integer.")
            if not 0 <= value <= 99:
                raise ValueError(f"position {name} must be between 0 and 99.")

    def as_dict(self) -> dict[str, int]:
        return {"x": self.x, "y": self.y}


@dataclass(slots=True)
class Robot:
    id: str
    position: Position
    battery_percent: float = 100.0
    max_payload: float = 10.0
    status: RobotStatus = RobotStatus.IDLE
    current_task_id: str | None = None
    path: list[Position] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_identifier(self.id, "robot id")
        self.battery_percent = validate_number(self.battery_percent, "battery_percent", 0, 100)
        self.max_payload = validate_number(self.max_payload, "max_payload", 0.01, 1000)
        if not isinstance(self.status, RobotStatus):
            self.status = RobotStatus(self.status)

    def as_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "position": self.position.as_dict(),
            "battery_percent": round(self.battery_percent, 2),
            "max_payload": self.max_payload,
            "status": self.status.value,
            "current_task_id": self.current_task_id,
            "path": [point.as_dict() for point in self.path],
        }


@dataclass(slots=True)
class Task:
    id: str
    position: Position
    payload: float = 1.0
    priority: int = 5
    status: TaskStatus = TaskStatus.PENDING
    assigned_robot_id: str | None = None

    def __post_init__(self) -> None:
        validate_identifier(self.id, "task id")
        self.payload = validate_number(self.payload, "payload", 0.01, 1000)
        if isinstance(self.priority, bool) or not isinstance(self.priority, int) or not 1 <= self.priority <= 10:
            raise ValueError("priority must be an integer between 1 and 10.")
        if not isinstance(self.status, TaskStatus):
            self.status = TaskStatus(self.status)

    def as_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "position": self.position.as_dict(),
            "payload": self.payload,
            "priority": self.priority,
            "status": self.status.value,
            "assigned_robot_id": self.assigned_robot_id,
        }
