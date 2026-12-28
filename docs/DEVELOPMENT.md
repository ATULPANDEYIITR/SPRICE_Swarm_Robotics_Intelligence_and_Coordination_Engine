# Development guide

## Prerequisites

- Python 3.11 or later.
- CMake 3.20 or later and a C++17 compiler for the native planner.
- Node.js for checking dashboard JavaScript syntax.
- Docker Engine and the Compose plugin for container validation.

The Python application has no third-party runtime dependencies. Package installation uses the setuptools build backend declared in `pyproject.toml`.

## Python setup

From the repository root:

```bash
python -m pip install --no-deps -e .
python -m sprice --check
```

To run the local API and dashboard:

```bash
python -m sprice --host 127.0.0.1 --port 8080
```

Use `python main.py` instead when running directly from a source checkout.

## Test and quality commands

```bash
python -m compileall -q src tests main.py
python -m unittest discover --start-directory tests --verbose
node --check src/sprice/web/app.js
```

The Python test suite covers models, path planning, allocation/simulation behavior, event analytics, API validation, event-feed limits, and task cancellation.

## C++ build and tests

```bash
cmake -S . -B build -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

Run the demonstration planner directly after building:

```bash
./build/sprice-demo --self-test
```

On Windows, the generated executable is usually under `build/Debug` or `build/Release`, depending on the selected CMake generator.

## Windows PowerShell quick start

```powershell
py -3.13 -m pip install --no-deps -e .
py -3.13 -m sprice --check
py -3.13 -m unittest discover --start-directory tests --verbose
node --check src/sprice/web/app.js
cmake -S . -B build -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

## CI workflow

`.github/workflows/ci.yml` checks Python 3.11, 3.12, and 3.13, compiles Python modules, runs the unittest suite and CLI smoke check, validates browser JavaScript syntax, builds/tests the C++17 planner, and builds the Docker image. CI has read-only repository-content permissions.

Dependabot checks pip, GitHub Actions, and Docker dependencies monthly.

## Contribution workflow

1. Create a focused branch from the latest `main`.
2. Keep each commit focused on one logical change.
3. Add or update tests with behavior changes.
4. Run the relevant Python, JavaScript, C++, and container checks.
5. Update the API/architecture/operations documentation when public behavior changes.
6. Open a pull request and retain CI evidence.

Do not commit secrets, local virtual environments, build outputs, or local simulator telemetry.
