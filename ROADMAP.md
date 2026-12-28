# SPRICE development roadmap

This backlog is prioritized around the existing simulator, planner, operations API, and deployment model. Items describe future work and are not claims of implementation.

## Priority 1 — Reliability and operator safety

1. Add a typed application settings model with explicit environment-variable validation.
2. Add scenario export/import with versioned schemas and validation before state replacement.
3. Add task deadlines, expiry, and service-level metrics.
4. Add robot maintenance and charging states with explicit recharge operations.
5. Add a robot command lifecycle for pause, resume, and controlled shutdown.
6. Add dynamic obstacle updates with route invalidation and safe replanning.
7. Add planner invariants and collision/deadlock detection as independent safety monitors.
8. Add simulation replay with deterministic command/event recording.

## Priority 2 — Planning and swarm intelligence

9. Add weighted terrain costs and risk-aware path planning.
10. Add multi-objective allocation using travel time, energy, payload, priority, and robot capability.
11. Add route energy estimation and explicit return-to-base reserve planning.
12. Add congestion-aware assignment and coordinated route deconfliction.
13. Add planner benchmarks across grid sizes, obstacle densities, and fleet sizes.
14. Add property-based and fuzz tests for coordinates, maps, tasks, and planner invariants.
15. Add cross-language parity tests for Python and C++ path planning.

## Priority 3 — Platform engineering

16. Add API versioning and a generated OpenAPI contract.
17. Add authentication, role-based authorization, and operator/auditor roles.
18. Add persistent storage for scenarios, robots, tasks, and event history.
19. Add a durable audit log with actor identity and immutable transition records.
20. Add server-sent events or WebSocket streaming to replace dashboard polling.
21. Add Prometheus-compatible metrics, structured logs, and distributed tracing.
22. Add rate limits, bounded connection handling, and graceful shutdown behavior.
23. Add an automated dependency and container vulnerability scanning policy.
24. Add deployment profiles for a secured reverse proxy and managed container runtime.
25. Add backup, restore, migration, and disaster-recovery procedures.

## Priority 4 — Robotics integration

26. Add a ROS 2 adapter behind a transport-independent robot interface.
27. Add hardware abstraction and capability profiles for heterogeneous platforms.
28. Add simulated sensor noise, localization drift, communication loss, and actuator constraints.
29. Add safety-case documentation and hardware-in-the-loop testing before any physical deployment.
30. Add multi-process/distributed coordination only after the single-process consistency model is measured and documented.
