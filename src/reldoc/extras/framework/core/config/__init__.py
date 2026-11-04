"""How to reach the extra cache.

What: `RedisSettings` reads `REDIS_*` from the environment and `.env`.
Why: the Redis cache was planned as an extra and never built, so its settings stay out of the
core `Settings`.
"""
