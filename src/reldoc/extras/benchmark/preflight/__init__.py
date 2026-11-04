"""The checks before an official run.

What: `PreflightChecker` returns a `PreconditionDto` per condition an official run needs: the
machine is quiet (turbo, SMT, governor), the client runs apart from the databases, monitoring is
off, and the durability settings and indexes are the expected ones.
Why: a run that starts in the wrong state wastes hours and gives numbers that look valid.

Its supporting types live in `dtos/`.
"""
