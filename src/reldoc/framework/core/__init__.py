"""Core: configuration, logging, errors and time measurement.

What: the pieces every other layer imports.
Why: they sit at the bottom of the layers, so they depend on nothing else in the project.

- `Project`: the public name and version of the project, written in one place.
- `config/`: settings read from the environment and `.env`, and the shared enums.
- `errors/`: the exception hierarchy, rooted at `ReldocError`.
- `logs/`: one log line per event, in UTC, to stderr; a level saves it in its session folder.
- `bench/`: the `Stopwatch` every measurement uses.
- `files/`: `JsonFile`, how a record is saved to disk.
"""
