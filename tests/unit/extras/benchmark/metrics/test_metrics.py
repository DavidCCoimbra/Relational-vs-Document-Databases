from __future__ import annotations

from prometheus_client import CollectorRegistry

from reldoc.extras.benchmark.metrics.PrometheusLoadObserver import PrometheusLoadObserver
from reldoc.extras.benchmark.metrics.PrometheusRunObserver import PrometheusRunObserver


def value(registry: CollectorRegistry, name: str, **labels: str) -> float | None:
    return registry.get_sample_value(name, labels)


def observer(registry: CollectorRegistry) -> PrometheusRunObserver:
    return PrometheusRunObserver("gateway:9091", registry=registry, push=lambda _: None)


def test_each_call_keeps_its_latest_time_per_database_and_operation() -> None:
    registry = CollectorRegistry()
    run = observer(registry)

    run.operation("mysql", "R9", 0.020, failed=False)
    run.operation("mysql", "R9", 0.009, failed=False)

    assert value(registry, "reldoc_last_call_seconds", target="mysql", kind="R9") == 0.009
    assert value(registry, "reldoc_operations_total", target="mysql", kind="R9") == 2


def test_progress_shows_only_the_current_phase() -> None:
    registry = CollectorRegistry()
    run = observer(registry)

    run.progress("time, warmup", 3, 33)
    run.progress("time, measured", 4, 33)

    assert value(registry, "reldoc_progress_done", phase="time, warmup") is None
    assert value(registry, "reldoc_progress_done", phase="time, measured") == 4


def test_the_work_of_a_call_keeps_rows_read_and_returned() -> None:
    registry = CollectorRegistry()

    observer(registry).work("mongo", "R8", read=408_729, returned=12)

    assert value(registry, "reldoc_rows_read", target="mongo", kind="R8") == 408_729
    assert value(registry, "reldoc_rows_returned", target="mongo", kind="R8") == 12


def test_the_load_counts_rows_against_the_plan() -> None:
    registry = CollectorRegistry()
    load = PrometheusLoadObserver("gateway:9091", registry=registry, push=lambda _: None)

    load.planned("mysql", "ratings", 100)
    load.written("mysql", "ratings", 40)
    load.written("mysql", "ratings", 40)

    assert value(registry, "reldoc_load_rows_planned", target="mysql", table="ratings") == 100
    assert value(registry, "reldoc_load_rows_written_total", target="mysql", table="ratings") == 80


def test_closing_pushes_what_is_left() -> None:
    pushed: list[CollectorRegistry] = []
    registry = CollectorRegistry()

    with PrometheusRunObserver("gateway:9091", registry=registry, push=pushed.append) as run:
        run.operation("mongo", "W1", 0.003, failed=False)

    assert pushed == [registry]


def test_a_gateway_that_does_not_answer_never_stops_the_run() -> None:
    def refuse(_: CollectorRegistry) -> None:
        raise ConnectionRefusedError

    with PrometheusRunObserver("gateway:9091", registry=CollectorRegistry(), push=refuse) as run:
        run.operation("mongo", "W1", 0.003, failed=True)
