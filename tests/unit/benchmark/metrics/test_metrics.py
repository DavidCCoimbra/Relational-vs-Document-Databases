from __future__ import annotations

from reldoc.benchmark.metrics.NullRunObserver import NullRunObserver

# --- NullRunObserver -----------------------------------------------------------


def test_the_null_observer_accepts_everything() -> None:
    observer = NullRunObserver()
    observer.run_started("mysql", "uniform", 4)
    observer.operation("mysql", "R1", 0.1, failed=False)
    observer.transactions_retried("mysql", 2)
    observer.run_finished("mysql", "uniform")
