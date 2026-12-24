"""Deterministic four-connected A* path planning."""

from __future__ import annotations

import heapq
from itertools import count
from collections.abc import Iterable

from .models import Position


def astar(
    start: Position,
    goal: Position,
    width: int,
    height: int,
    obstacles: Iterable[Position] = (),
) -> list[Position] | None:
    """Return a shortest path (excluding start, including goal), or None if blocked.

    The planner uses Manhattan distance and deterministic neighbor ordering. It does
    not allow diagonal moves, corner cutting, or movement outside the grid.
    """
    if (isinstance(width, bool) or not isinstance(width, int) or not 1 <= width <= 100
            or isinstance(height, bool) or not isinstance(height, int) or not 1 <= height <= 100):
        raise ValueError("grid dimensions must be integers between 1 and 100.")
    blocked = set(obstacles)

    def in_bounds(point: Position) -> bool:
        return 0 <= point.x < width and 0 <= point.y < height

    if not in_bounds(start) or not in_bounds(goal) or start in blocked or goal in blocked:
        return None
    if start == goal:
        return []

    directions = ((0, -1), (1, 0), (0, 1), (-1, 0))
    sequence = count()
    frontier: list[tuple[int, int, int, int, int, Position]] = []
    heapq.heappush(frontier, (abs(start.x - goal.x) + abs(start.y - goal.y), 0, start.y, start.x, next(sequence), start))
    came_from: dict[Position, Position] = {}
    cost_so_far: dict[Position, int] = {start: 0}

    while frontier:
        _, current_cost, _, _, _, current = heapq.heappop(frontier)
        if current_cost != cost_so_far.get(current):
            continue
        if current == goal:
            path: list[Position] = []
            cursor = goal
            while cursor != start:
                path.append(cursor)
                cursor = came_from[cursor]
            path.reverse()
            return path

        for dx, dy in directions:
            next_x, next_y = current.x + dx, current.y + dy
            if not (0 <= next_x < width and 0 <= next_y < height):
                continue
            neighbor = Position(next_x, next_y)
            if neighbor in blocked:
                continue
            next_cost = current_cost + 1
            if next_cost >= cost_so_far.get(neighbor, 1_000_000_000):
                continue
            cost_so_far[neighbor] = next_cost
            came_from[neighbor] = current
            heuristic = abs(neighbor.x - goal.x) + abs(neighbor.y - goal.y)
            heapq.heappush(
                frontier,
                (next_cost + heuristic, next_cost, neighbor.y, neighbor.x, next(sequence), neighbor),
            )
    return None
