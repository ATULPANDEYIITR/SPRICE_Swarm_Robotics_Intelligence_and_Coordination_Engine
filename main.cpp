#include "sprice/grid_planner.hpp"

#include <cstdlib>
#include <iostream>
#include <string>

int main(int argc, char** argv) {
    const bool self_test = argc > 1 && std::string(argv[1]) == "--self-test";
    sprice::Grid grid{8, 5, {}};
    for (int y = 0; y < grid.height; ++y) {
        if (y != 2) {
            grid.obstacles.insert(sprice::Position{3, y});
        }
    }

    const auto path = sprice::find_path(grid, {0, 0}, {7, 4});
    if (!path.has_value() || path->empty()
        || (path->front() != sprice::Position{0, 1} && path->front() != sprice::Position{1, 0})
        || path->back() != sprice::Position{7, 4}) {
        std::cerr << "SPRICE planner self-test failed.\n";
        return EXIT_FAILURE;
    }
    for (const auto& point : *path) {
        if (grid.obstacles.count(point) != 0U) {
            std::cerr << "Planner returned an obstacle cell.\n";
            return EXIT_FAILURE;
        }
    }

    if (self_test) {
        std::cout << "SPRICE C++ planner self-test passed (" << path->size() << " moves).\n";
        return EXIT_SUCCESS;
    }

    std::cout << "SPRICE | Swarm Robotics Intelligence & Coordination Engine\n";
    std::cout << "C++17 reference planner | shortest route: " << path->size() << " moves\n";
    for (const auto& point : *path) {
        std::cout << "(" << point.x << ", " << point.y << ")\n";
    }
    return EXIT_SUCCESS;
}
