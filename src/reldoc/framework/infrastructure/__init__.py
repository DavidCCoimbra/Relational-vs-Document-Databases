"""Infrastructure: connections to the stores and health checks.

What: opening and closing MySQL, MongoDB and Redis, and checking that each one is up.
Why: the connection options that matter for a fair comparison (pool size, durability, no extra
round trips) live in one place. No domain logic: it never knows what a movie is.

- `connections/`: one class per store, all with the same open/use/close lifecycle.
- `health/`: the minimal request to each store, timed, and whether it is healthy.
- `servers/`: what each database server says about its settings, cache and background work.
"""
