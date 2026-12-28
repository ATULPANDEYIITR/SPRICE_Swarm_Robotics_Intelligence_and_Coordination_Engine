# SPRICE — Swarm Robotics Intelligence and Coordination Engine

SPRICE is a local-first, deterministic multi-robot simulator with priority-aware mission allocation, four-connected A* navigation, a Python operations API, a browser dashboard, and a C++17 reference path planner.

> **Project status: Alpha. Simulation only.** SPRICE is not certified or validated for controlling physical robots, safety-critical systems, or autonomous deployments. The built-in HTTP server is unauthenticated and must not be exposed directly to untrusted networks.

## Current capabilities

- **Swarm simulation:** bounded grid environments, static obstacles, robot positions, battery levels, payload limits, and deterministic simulation ticks.
- **Mission allocation:** priority-ordered assignment to feasible idle robots using path length, payload capacity, battery reserve, and deterministic tie-breaking.
- **Path planning:** shortest four-connected A* routes with Manhattan heuristic, obstacle avoidance, and deterministic neighbor ordering in Python and C++17.
- **Collision-aware movement:** the simulation prevents robots from entering currently occupied or already reserved cells during a tick.
- **Mission lifecycle:** create, assign, complete, and cancel tasks. Cancellation releases the assigned robot and clears its remaining route.
- **Operations API:** local HTTP endpoints for health, state, analytics, event history, simulation stepping, reset, robot registration, task dispatch, and cancellation.
- **Live dashboard:** arena visualization, fleet state, mission queue, activity stream, analytics cards, and task cancellation controls.
- **Telemetry and analytics:** bounded in-memory event history, fleet utilization, battery health bands, mission completion, and priority distribution.
- **C++17 planner:** standalone planner library and command-line self-test.
- **Quality automation:** Python version matrix, C++ build/tests, browser JavaScript syntax validation, Docker image build, and Dependabot update checks.

## Architecture

```text
SPRICE/
├── .github/
│   ├── dependabot.yml
│   └── workflows/ci.yml
├── cpp/
│   ├── include/sprice/grid_planner.hpp
│   ├── src/grid_planner.cpp
│   └── tests/grid_planner_tests.cpp
├── docs/
│   ├── API.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT.md
│   └── OPERATIONS.md
├── src/sprice/
│   ├── analytics.py
│   ├── allocator.py
│   ├── api.py
│   ├── engine.py
│   ├── models.py
│   ├── planner.py
│   └── web/
├── tests/
│   ├── test_analytics.py
│   ├── test_api.py
│   ├── test_engine.py
│   ├── test_models.py
│   └── test_planner.py
├── CMakeLists.txt
├── Dockerfile
├── compose.yaml
├── main.cpp
├── main.py
├── pyproject.toml
├── ROADMAP.md
└── SECURITY.md
```

See [Architecture](docs/ARCHITECTURE.md) for module responsibilities and design boundaries.

## Quick start

Requires Python 3.11 or later.

### Install and run

```bash
python -m pip install --no-deps -e .
python -m sprice --check
python -m sprice --host 127.0.0.1 --port 8080
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080).

A source-checkout alternative is `python main.py --host 127.0.0.1 --port 8080`.

### Run automated checks

```bash
python -m compileall -q src tests main.py
python -m unittest discover --start-directory tests --verbose
node --check src/sprice/web/app.js

cmake -S . -B build -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

See [Development](docs/DEVELOPMENT.md) for Windows PowerShell commands, test details, and contribution guidance.

## Run with Docker Compose

Docker Engine with the Compose plugin is required.

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f sprice
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). The host port is deliberately bound to loopback. The container runs as an unprivileged user with a read-only root filesystem, dropped Linux capabilities, a temporary filesystem for `/tmp`, and a health check.

Stop the service with:

```bash
docker compose down
```

See [Operations](docs/OPERATIONS.md) before adapting the container for another environment.

## HTTP API

All routes are served from the same origin as the dashboard. See [API reference](docs/API.md) for request/response examples.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Liveness check |
| GET | `/api/state` | Full simulation snapshot |
| GET | `/api/analytics` | Versioned fleet and mission analytics |
| GET | `/api/events?limit=20` | Bounded recent event feed |
| POST | `/api/step` | Advance 1–100 simulation ticks |
| POST | `/api/reset` | Restore the built-in scenario |
| POST | `/api/robots` | Register a robot |
| POST | `/api/tasks` | Create a mission |
| POST | `/api/tasks/{id}/cancel` | Cancel a pending or assigned mission |

## Engineering boundaries

- Simulation state and the 100-event ring buffer are in memory. They are lost when the process restarts.
- There is no database, authentication system, user/role model, ROS 2 adapter, hardware interface, persistent audit store, or production telemetry pipeline yet.
- The HTTP server is intended for localhost/trusted simulation use. Put an authenticated reverse proxy and TLS in front of any externally reachable instance.
- The C++ planner is a standalone reference library. It is not currently called by the Python simulation engine.
- Navigation uses static obstacles and four-connected movement. Dynamic obstacle sensing, physical robot kinematics, communications faults, and safety certification are out of scope.

## Security and roadmap

Read [SECURITY.md](SECURITY.md) for reporting and deployment boundaries. The prioritized next-stage engineering backlog is in [ROADMAP.md](ROADMAP.md).

## License

No license file is currently included. Until a license is added, do not assume that the source is available for unrestricted reuse or redistribution.
