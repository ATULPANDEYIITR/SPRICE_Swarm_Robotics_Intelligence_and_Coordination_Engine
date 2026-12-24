#include "sprice/grid_planner.hpp"

#include <algorithm>
#include <cstdlib>
#include <map>
#include <queue>
#include <tuple>
#include <utility>

namespace sprice {

bool Position::operator==(const Position& other) const noexcept {
    return x == other.x && y == other.y;
}

bool Position::operator!=(const Position& other) const noexcept {
    return !(*this == other);
}

bool Position::operator<(const Position& other) const noexcept {
    return std::tie(y, x) < std::tie(other.y, other.x);
}

std::optional<std::vector<Position>> find_path(
    const Grid& grid,
    const Position& start,
    const Position& goal
) {
    if (grid.width <= 0 || grid.height <= 0) {
        return std::nullopt;
    }
    const auto in_bounds = [&grid](const Position& point) {
        return point.x >= 0 && point.y >= 0 && point.x < grid.width && point.y < grid.height;
    };
    if (!in_bounds(start) || !in_bounds(goal)
        || grid.obstacles.count(start) != 0U || grid.obstacles.count(goal) != 0U) {
        return std::nullopt;
    }
    if (start == goal) {
        return std::vector<Position>{};
    }

    struct Entry {
        int estimate;
        int cost;
        Position point;
        bool operator>(const Entry& other) const noexcept {
            return std::tie(estimate, cost, point.y, point.x)
                > std::tie(other.estimate, other.cost, other.point.y, other.point.x);
        }
    };
    const auto heuristic = [&goal](const Position& point) {
        return std::abs(point.x - goal.x) + std::abs(point.y - goal.y);
    };
    const std::vector<Position> directions{{0, -1}, {1, 0}, {0, 1}, {-1, 0}};
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> frontier;
    std::map<Position, int> cost_so_far;
    std::map<Position, Position> came_from;
    cost_so_far[start] = 0;
    frontier.push({heuristic(start), 0, start});

    while (!frontier.empty()) {
        const Entry current = frontier.top();
        frontier.pop();
        const auto known = cost_so_far.find(current.point);
        if (known == cost_so_far.end() || current.cost != known->second) {
            continue;
        }
        if (current.point == goal) {
            std::vector<Position> path;
            Position cursor = goal;
            while (cursor != start) {
                path.push_back(cursor);
                cursor = came_from.at(cursor);
            }
            std::reverse(path.begin(), path.end());
            return path;
        }

        for (const Position& direction : directions) {
            const Position next{current.point.x + direction.x, current.point.y + direction.y};
            if (!in_bounds(next) || grid.obstacles.count(next) != 0U) {
                continue;
            }
            const int next_cost = current.cost + 1;
            const auto previous = cost_so_far.find(next);
            if (previous != cost_so_far.end() && next_cost >= previous->second) {
                continue;
            }
            cost_so_far[next] = next_cost;
            came_from[next] = current.point;
            frontier.push({next_cost + heuristic(next), next_cost, next});
        }
    }
    return std::nullopt;
}

}  // namespace sprice
