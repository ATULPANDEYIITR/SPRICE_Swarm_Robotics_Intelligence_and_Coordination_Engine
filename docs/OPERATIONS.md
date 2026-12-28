# Operations guide

## Runtime model

SPRICE currently runs as one process with in-memory state. Robots, tasks, ticks, and event history are not persisted. Restarting the process starts a new demo scenario. The `POST /api/reset` endpoint also replaces the current state with the built-in demonstration scenario.

This version is intended for simulation and engineering evaluation, not for direct physical robot control.

## Local execution

The default bind address is `127.0.0.1`, and the default port is `8080`:

```bash
python -m sprice --host 127.0.0.1 --port 8080
```

Keep the service on loopback unless a reviewed deployment boundary has been configured.

## Container execution

The Compose file publishes the container port only on the host loopback interface:

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f sprice
docker compose down
```

The container:
- Runs as UID/GID 10001 rather than root.
- Uses a read-only root filesystem.
- Drops all Linux capabilities.
- Enables `no-new-privileges`.
- Uses a small temporary filesystem for `/tmp`.
- Limits process count.
- Includes an HTTP health check for `/api/health`.
- Publishes `127.0.0.1:8080` on the host by default.

Do not change the host port binding to a public interface without first adding and reviewing application authentication, authorization, TLS, rate limiting, resource limits, and operational monitoring.

## Health and observability

`GET /api/health` is a liveness check. `GET /api/state` provides a current simulation snapshot. `GET /api/analytics` provides derived fleet/mission metrics. `GET /api/events?limit=N` provides a bounded event window.

These endpoints are process-local. The project does not currently export Prometheus metrics, distributed traces, structured persistent logs, or an external telemetry stream.

## Data handling and recovery

No durable state store or backup/restore mechanism exists. Exporting or restoring scenarios is a future roadmap item. Until then, treat each process session as disposable and avoid entering operationally sensitive data.

## Troubleshooting

- **Port already in use:** choose another port using `--port` or change the Compose port mapping.
- **Dashboard shows disconnected:** inspect the process logs and request `/api/health` locally.
- **Mission remains pending:** check robot payload capacity, battery reserve, obstacles, and route reachability.
- **Mission cancellation returns 400:** completed and already-cancelled tasks are terminal.
- **Container is unhealthy:** inspect `docker compose logs sprice`, verify the health endpoint inside the container, and check the Docker image build.

## Production readiness

This repository is not currently production-ready for untrusted multi-user deployments or hardware control. A production target requires, at minimum, authenticated identity, authorization, persistent mission/event state, externalized configuration and secrets, TLS, request rate/connection limits, resource monitoring, backup and restore, hardware-specific validation, and a formal safety engineering process.
