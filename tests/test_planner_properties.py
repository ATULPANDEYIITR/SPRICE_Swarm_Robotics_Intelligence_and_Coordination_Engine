import random
import unittest
from collections import deque

from sprice.models import Position
from sprice.planner import astar


def shortest_distance(width, height, start, goal, obstacles):
    queue = deque([(start, 0)])
    visited = {start}
    directions = ((0, -1), (1, 0), (0, 1), (-1, 0))
    while queue:
        current, distance = queue.popleft()
        if current == goal:
            return distance
        for dx, dy in directions:
            point = Position(current.x + dx, current.y + dy)
            if not (0 <= point.x < width and 0 <= point.y < height):
                continue
            if point in obstacles or point in visited:
                continue
            visited.add(point)
            queue.append((point, distance + 1))
    return None


class AStarPropertyTests(unittest.TestCase):
    def test_seeded_random_grids_match_breadth_first_shortest_distance(self):
        generator = random.Random(1701)
        for case in range(120):
            width = generator.randint(2, 12)
            height = generator.randint(2, 12)
            start = Position(0, 0)
            goal = Position(width - 1, height - 1)
            obstacles = {
                Position(x, y)
                for x in range(width)
                for y in range(height)
                if Position(x, y) not in (start, goal) and generator.random() < 0.22
            }
            route = astar(start, goal, width, height, obstacles)
            expected = shortest_distance(width, height, start, goal, obstacles)
            with self.subTest(case=case, width=width, height=height):
                if expected is None:
                    self.assertIsNone(route)
                    continue
                self.assertIsNotNone(route)
                self.assertEqual(len(route), expected)
                previous = start
                for point in route:
                    self.assertNotIn(point, obstacles)
                    self.assertLessEqual(abs(point.x - previous.x) + abs(point.y - previous.y), 1)
                    self.assertEqual(abs(point.x - previous.x) + abs(point.y - previous.y), 1)
                    previous = point
                self.assertEqual(previous, goal)


if __name__ == "__main__":
    unittest.main()
