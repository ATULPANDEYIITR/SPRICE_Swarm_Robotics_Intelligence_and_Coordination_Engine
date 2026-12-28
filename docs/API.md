# HTTP API reference

The API is served by the SPRICE process and is intended for same-origin use by the dashboard. JSON responses use UTF-8. Mutating JSON endpoints require `Content-Type: application/json` and a request body no larger than 8 KiB.

## Health

`GET /api/health`

Returns a liveness response:

```json
{"status":"ok","service":"sprice","version":"0.1.0"}
```

This is a process-level liveness check, not a dependency/readiness check.

## State snapshot

`GET /api/state`

Returns the complete current simulation snapshot, including grid dimensions and obstacles, robot records, task records, summary metrics, and the latest event window.

## Analytics

`GET /api/analytics`

Returns a derived read model with `schema_version: 1`. The response has four main sections:

- `fleet`: robot count, active/idle/low-battery/offline counts, utilization percentage, average battery, and critical/low/normal battery bands.
- `missions`: total, pending, assigned, completed, cancelled, completion percentage, and critical/high/normal/low priority bands.
- `events`: size and counts by event type for the latest snapshot event window.

Utilization is active robots divided by total registered robots. Completion percentage is completed tasks divided by all task records; cancelled missions remain in the denominator.

## Recent events

`GET /api/events?limit=20`

Returns the newest events in chronological order. `limit` defaults to 20 and must be an integer from 1 through 100. The engine stores at most 100 records, so this is a bounded in-memory event feed, not an audit log.

```json
{
  "limit": 5,
  "events": [
    {"tick": 0, "type": "task_created", "message": "Task T-101 entered the queue."}
  ]
}
```

## Advance simulation

`POST /api/step`

Request body:

```json
{"steps": 1}
```

`steps` must be an integer from 1 through 100. Booleans are rejected even though Python treats them as integers.

Returns the updated full simulation snapshot.

## Reset built-in scenario

`POST /api/reset`

An empty body is accepted. An optional body must be a JSON object. This endpoint discards current in-memory scenario state and restores the built-in demo scenario.

## Register robot

`POST /api/robots`

Request body:

```json
{
  "id": "R-21",
  "x": 2,
  "y": 3,
  "battery_percent": 95,
  "max_payload": 4
}
```

Only `id`, `x`, and `y` are required. Battery defaults to 100 and maximum payload defaults to 10. IDs must use 1–64 letters, digits, dots, underscores, or hyphens. Coordinates must be inside the active grid and the selected cell must be free and unoccupied.

Returns HTTP 201 with the created robot and updated state.

## Create mission

`POST /api/tasks`

Request body:

```json
{
  "id": "T-205",
  "x": 10,
  "y": 5,
  "priority": 8,
  "payload": 1.5
}
```

Only `id`, `x`, and `y` are required. Priority defaults to 5 and must be an integer from 1 through 10. Payload defaults to 1 and must be between 0.01 and 1000. Active tasks cannot share a target cell; completed or cancelled tasks do not reserve their old target.

Returns HTTP 201 with the created task and updated state.

## Cancel mission

`POST /api/tasks/{id}/cancel`

No body is required. A pending or assigned task is moved to the `cancelled` terminal state. If assigned, the robot's current task reference and route are cleared and its status is returned to `idle` or `low_battery` according to its remaining battery reserve.

- HTTP 200: cancellation succeeded; returns the cancelled task and updated state.
- HTTP 400: task is already completed or cancelled.
- HTTP 404: task identifier does not exist.

## Error handling

Validation failures generally return HTTP 400 with an `error` message. Unknown routes return HTTP 404. Unknown task cancellation returns HTTP 404. Unsupported CORS preflight returns HTTP 405 because the API is designed for same-origin requests.

## Security note

The built-in API has no authentication or authorization. Do not expose it to untrusted networks. Use localhost binding or a trusted deployment boundary with an authenticated reverse proxy and TLS.
