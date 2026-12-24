"""CLI entrypoint for SPRICE."""

from __future__ import annotations

import argparse
import os

from .engine import create_demo_engine
from .api import serve
from .planner import astar
from .models import Position


def _positive_port(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("port must be an integer") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def main() -> int:
    parser = argparse.ArgumentParser(description="SPRICE swarm robotics simulator and local dashboard")
    parser.add_argument("--host", default=os.getenv("SPRICE_HOST", "127.0.0.1"), help="bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=_positive_port, default=os.getenv("SPRICE_PORT", "8080"), help="HTTP port (default: 8080)")
    parser.add_argument("--check", action="store_true", help="run a local engine smoke check and exit")
    args = parser.parse_args()

    if args.check:
        engine = create_demo_engine()
        route = astar(Position(0, 0), Position(2, 2), 4, 4)
        if route is None or len(engine.snapshot()["robots"]) != 3:
            print("SPRICE smoke check failed.")
            return 1
        print("SPRICE smoke check passed.")
        return 0

    serve(create_demo_engine(), args.host, int(args.port))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
