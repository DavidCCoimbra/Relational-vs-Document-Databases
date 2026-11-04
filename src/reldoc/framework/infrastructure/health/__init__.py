"""Health checks.

What: each check makes the smallest request to one store, times it and reports a status.
Why: `reldoc doctor` and the integration tests confirm the stack is ready before anything is
measured; a store that is down shows as unhealthy instead of crashing the run.

- `HealthCheckBase`: runs a probe and turns the expected failures into an unhealthy status.
- `MySQLHealthCheck`, `MongoHealthCheck`: the probe of each database.
- `HealthCheckRunner`: opens the three connections, runs the three checks, closes everything.
- `HealthCheckStatusDto`: the result of one check.

Its supporting types live in `abstracts/`, `dtos/`.
"""
