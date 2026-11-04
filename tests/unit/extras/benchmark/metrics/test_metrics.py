from __future__ import annotations

from prometheus_client import CollectorRegistry

from reldoc.extras.benchmark.metrics.PrometheusRunObserver import PrometheusRunObserver


def value(registry: CollectorRegistry, name: str, **labels: str) -> float | None:
    return registry.get_sample_value(name, labels)


def test_each_call_keeps_its_latest_time_per_database_and_operation() -> None:
    registry = CollectorRegistry()
    observer = PrometheusRunObserver(registry, push=lambda _: None)

    observer.operation("mysql", "R9", 0.020, failed=False)
    observer.operation("mysql", "R9", 0.009, failed=False)

    assert value(registry, "reldoc_last_call_seconds", target="mysql", kind="R9") == 0.009
    assert value(registry, "reldoc_operations_total", target="mysql", kind="R9") == 2


def test_closing_pushes_what_is_left() -> None:
    pushed: list[CollectorRegistry] = []
    registry = CollectorRegistry()

    with PrometheusRunObserver(registry, push=pushed.append) as observer:
        observer.operation("mongo", "W1", 0.003, failed=False)

    assert pushed == [registry]


def test_a_gateway_that_does_not_answer_never_stops_the_run() -> None:
    def refuse(_: CollectorRegistry) -> None:
        raise ConnectionRefusedError

    with PrometheusRunObserver(CollectorRegistry(), push=refuse) as observer:
        observer.operation("mongo", "W1", 0.003, failed=True)
