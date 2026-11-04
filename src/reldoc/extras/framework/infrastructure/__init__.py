"""The extra cache, Redis: planned beside the two databases, never part of the comparison.

- `connections/`: `RedisConnection`, the client.
- `health/`: `RedisHealthCheck`, run by `reldoc doctor --redis`.
"""
