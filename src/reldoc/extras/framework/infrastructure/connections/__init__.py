"""The Redis client.

What: `RedisConnection` opens Redis with the same lifecycle as the database connections.
Why: the cache was planned as an extra; it shares the core's `ConnectionBase`.
"""
