#pragma once

#include <optional>
#include <set>
#include <vector>

namespace sprice {

struct Position {
    int x{};
    int y{};

    bool operator==(const Position& other) const noexcept;
    bool operator!=(const Position& other) const noexcept;
    bool operator<(const Position& other) const noexcept;
};

struct Grid {
    int width{};
    int height{};
    std::set<Position> obstacles;
};

// Returns a shortest four-connected path excluding start and including goal.
// A missing optional means that the route is invalid or unreachable.
std::optional<std::vector<Position>> find_path(
    const Grid& grid,
    const Position& start,
    const Position& goal
);

}  // namespace sprice
