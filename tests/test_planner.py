import unittest

from sprice.models import Position
from sprice.planner import astar


class AStarTests(unittest.TestCase):
    def test_finds_shortest_route_around_wall_gap(self):
        obstacles = {Position(2, y) for y in range(5) if y != 2}
        path = astar(Position(0, 0), Position(4, 4), 5, 5, obstacles)
        self.assertIsNotNone(path)
        self.assertEqual(path[0], Position(1, 0))
        self.assertEqual(path[-1], Position(4, 4))
        self.assertEqual(len(path), 8)
        self.assertTrue(all(point not in obstacles for point in path))

    def test_same_cell_returns_empty_path(self):
        self.assertEqual(astar(Position(1, 1), Position(1, 1), 3, 3), [])

    def test_unreachable_or_invalid_route_returns_none(self):
        wall = {Position(1, y) for y in range(3)}
        self.assertIsNone(astar(Position(0, 1), Position(2, 1), 3, 3, wall))
        self.assertIsNone(astar(Position(0, 0), Position(3, 0), 3, 3))

    def test_path_is_deterministic(self):
        start, goal = Position(0, 0), Position(3, 2)
        self.assertEqual(astar(start, goal, 4, 3), astar(start, goal, 4, 3))


if __name__ == "__main__":
    unittest.main()
