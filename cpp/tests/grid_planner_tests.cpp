#include "sprice/grid_planner.hpp"

#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

namespace {

bool expect(bool condition, const std::string& message) {
    if (!condition) {
        std::cerr << "[FAIL] " << message << '\n';
        return false;
    }
    std::cout << "[PASS] " << message << '\n';
    return true;
}

int manhattan(const sprice::Position& left, const sprice::Position& right) {
    const int dx = left.x - right.x;
    const int dy = left.y - right.y;
    return (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy);
}

bool valid_path(
    const sprice::Grid& grid,
    const sprice::Position& start,
    const sprice::Position& goal,
    const std::vector<sprice::Position>& path
) {
    sprice::Position previous = start;
    for (const auto& point : path) {
        if (point.x < 0 || point.y < 0 || point.x >= grid.width || point.y >= grid.height) {
            return false;
        }
        if (grid.obstacles.count(point) != 0U || manhattan(previous, point) != 1) {
            return false;
        }
        previous = point;
    }
    return previous == goal;
}

}  // namespace

int main() {
    bool ok = true;

    const sprice::Grid open_grid{6, 5, {}};
    const auto direct = sprice::find_path(open_grid, {0, 0}, {5, 4});
    ok &= expect(direct.has_value(), "open grid has a path");
    if (direct.has_value()) {
        ok &= expect(direct->size() == 9U, "A* returns a Manhattan-shortest path");
        ok &= expect(direct->front() != sprice::Position{0, 0}, "path excludes the start cell");
        ok &= expect(direct->back() == sprice::Position{5, 4}, "path includes the goal cell");
        ok &= expect(valid_path(open_grid, {0, 0}, {5, 4}, *direct), "path steps are adjacent and in bounds");
    }

    const sprice::Grid wall_with_gap{
        5,
        5,
        {sprice::Position{2, 0}, sprice::Position{2, 1}, sprice::Position{2, 3}, sprice::Position{2, 4}}
    };
    const auto around_wall = sprice::find_path(wall_with_gap, {0, 0}, {4, 4});
    ok &= expect(around_wall.has_value(), "planner routes through a wall gap");
    if (around_wall.has_value()) {
        ok &= expect(valid_path(wall_with_gap, {0, 0}, {4, 4}, *around_wall), "wall-gap route never enters an obstacle");
    }

    const auto same_cell = sprice::find_path(open_grid, {2, 2}, {2, 2});
    ok &= expect(same_cell.has_value() && same_cell->empty(), "same-cell route is an empty path");
    ok &= expect(!sprice::find_path(open_grid, {-1, 0}, {2, 2}).has_value(), "out-of-bounds start is rejected");
    ok &= expect(!sprice::find_path(open_grid, {0, 0}, {6, 4}).has_value(), "out-of-bounds goal is rejected");

    const sprice::Grid blocked_endpoint{3, 3, {sprice::Position{1, 1}}};
    ok &= expect(!sprice::find_path(blocked_endpoint, {1, 1}, {2, 2}).has_value(), "blocked start is rejected");
    ok &= expect(!sprice::find_path(blocked_endpoint, {0, 0}, {1, 1}).has_value(), "blocked goal is rejected");

    const sprice::Grid sealed{3, 3, {
        sprice::Position{1, 0}, sprice::Position{1, 1}, sprice::Position{1, 2}
    }};
    ok &= expect(!sprice::find_path(sealed, {0, 1}, {2, 1}).has_value(), "unreachable goal returns no route");
    ok &= expect(!sprice::find_path(sprice::Grid{0, 3, {}}, {0, 0}, {0, 1}).has_value(), "invalid grid dimensions are rejected");

    const auto deterministic_a = sprice::find_path(open_grid, {0, 0}, {5, 4});
    const auto deterministic_b = sprice::find_path(open_grid, {0, 0}, {5, 4});
    ok &= expect(deterministic_a == deterministic_b, "identical inputs produce a deterministic route");

    if (!ok) {
        return EXIT_FAILURE;
    }
    std::cout << "All SPRICE C++ planner tests passed.\n";
    return EXIT_SUCCESS;
}
