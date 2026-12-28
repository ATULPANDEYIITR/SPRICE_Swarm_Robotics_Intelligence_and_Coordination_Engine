# SPRICE architecture

## System context

SPRICE is a deterministic, local-first simulation application. The Python implementation owns the in-memory world state and exposes it to a browser dashboard through a same-origin HTTP API. The C++17 planner is a separate reference implementation for algorithm comparison and native use.

```text
Browser dashboard
   |  GET /api/state, /api/analytics, /api/events
   |  POST /api/step, /api/tasks, /api/tasks/{id}/cancel, ...
   v
HTTP adapter (src/sprice/api.py)
   |
   +--> SwarmEngine (src/sprice/engine.py) -- RLock-protected state
   |       |
   |       +--> Domain models (models.py)
   |       +--> Task allocator (allocator.py)
   |       +--> A* path planner (planner.py)
   |       +--> Bounded event ring buffer
   |
   +--> Analytics projection (analytics.py)
   
Standalone C++17 planner:
cpp/include/sprice/grid_planner.hpp
cpp/src/grid_planner.cpp
cpp/tests/grid_planner_tests.cpp
```

## Module responsibilities

### Domain model

`models.py` defines validated `Position`, `Robot`, and `Task` objects and enumerated robot/task lifecycle states. Identifiers, coordinate bounds, payloads, battery percentages, and task priorities are validated at construction.

### Path planner

`planner.py` implements deterministic four-connected A* search. Manhattan distance is admissible for unit-cost orthogonal moves. A route excludes the start and includes the destination. Invalid, blocked, or unreachable routes return `None`.

The C++17 implementation in `cpp/src/grid_planner.cpp` follows the same basic contract. It is built as a static library and tested independently; no language binding currently connects it to Python.

### Allocator

`allocator.py` orders pending work by descending priority and stable task identifier. Feasible idle robots are evaluated using payload capacity, static and other-robot occupancy, path length, energy cost, and battery reserve. The selected robot is removed from the candidate pool for the current allocation pass, producing one-to-one assignments.

### Simulation engine

`engine.py` owns the grid, robots, tasks, tick counter, and a bounded event deque. An `RLock` protects state-changing operations and snapshots. Each tick attempts allocation, then advances robots in deterministic identifier order while reserving destination cells to avoid same-tick conflicts.

Task cancellation is performed under the same lock as assignment and stepping. An assigned robot is released, its route is cleared, and the cancellation event is appended before the updated state is returned.

### Analytics

`analytics.py` builds a read-only analytics projection from a snapshot. The response includes a schema version, fleet utilization, average battery, battery bands, mission statuses, mission completion ratio, priority bands, and event counts. It does not store historical time series or mutate the engine.

### HTTP adapter and dashboard

`api.py` uses Python's standard-library `ThreadingHTTPServer`. JSON request bodies are bounded and require `application/json`; static files are exposed from an explicit allowlist. Responses include browser security headers. The dashboard uses the same origin and has no third-party runtime dependencies.

## State and consistency

- The engine is the single source of truth for the running process.
- API snapshots are derived under the engine lock.
- Analytics are computed from a snapshot and can become stale immediately after the request, like any read model.
- Event history is an in-memory ring buffer capped at 100 records. `/api/events` returns at most 100 newest records.
- A process restart resets the simulator. The demo reset endpoint restores the built-in scenario, not a persisted user scenario.

## Current design constraints

The current HTTP server is a development/trusted-network adapter, not a hardened public application server. There is no application authentication, role-based authorization, persistent database, durable event log, TLS termination, distributed coordination, or external telemetry broker.

The C++ and Python planners are currently separate implementations. Cross-language parity testing, ROS 2 integration, dynamic environments, and physical safety validation are future work.

## Extension guidance

New simulation rules belong in the domain/engine layer, not in HTTP handlers. API routes should parse and validate transport input, call a domain operation, and serialize a stable response. Analytics should remain derived and read-only. Expensive planning or batch evaluation should be benchmarked before adding concurrency or caching.
