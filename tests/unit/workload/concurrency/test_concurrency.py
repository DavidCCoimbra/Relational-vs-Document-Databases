from __future__ import annotations

import threading

import pytest

from reldoc.framework.core.errors.InvalidValueError import InvalidValueError
from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
from reldoc.workload.concurrency.Contention import Contention
from reldoc.workload.concurrency.RetryPolicy import RetryPolicy


class ConflictError(Exception):
    pass


def flaky(failures: int) -> tuple[list[int], object]:
    calls: list[int] = []

    def operation() -> None:
        calls.append(1)
        if len(calls) <= failures:
            raise ConflictError

    return calls, operation


def test_a_conflict_is_retried_until_it_succeeds() -> None:
    calls, operation = flaky(2)
    retries: list[int] = []

    RetryPolicy().run(
        operation,  # type: ignore[arg-type]
        is_retryable=lambda e: isinstance(e, ConflictError),
        on_retry=lambda: retries.append(1),
        sleep=lambda _: None,
    )

    assert (len(calls), len(retries)) == (3, 2)


def test_an_error_that_is_not_a_conflict_is_never_retried() -> None:
    calls, operation = flaky(1)

    with pytest.raises(ConflictError):
        RetryPolicy().run(
            operation,  # type: ignore[arg-type]
            is_retryable=lambda _: False,
            on_retry=lambda: None,
            sleep=lambda _: None,
        )
    assert len(calls) == 1


def test_after_the_last_attempt_the_conflict_is_raised() -> None:
    calls, operation = flaky(100)

    with pytest.raises(ConflictError):
        RetryPolicy(max_attempts=3).run(
            operation,  # type: ignore[arg-type]
            is_retryable=lambda _: True,
            on_retry=lambda: None,
            sleep=lambda _: None,
        )
    assert len(calls) == 3


def test_the_delay_grows_exponentially_up_to_a_limit() -> None:
    policy = RetryPolicy(first_delay_s=0.01, max_delay_s=0.05)

    assert [policy.delay_limit(n) for n in range(5)] == [0.01, 0.02, 0.04, 0.05, 0.05]


def test_the_counter_is_safe_across_threads() -> None:
    counter = ConflictCounter()

    def add_many() -> None:
        for _ in range(1000):
            counter.add()

    threads = [threading.Thread(target=add_many) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert counter.value() == 8000


def test_contention_since_subtracts_what_each_database_reports() -> None:
    before = Contention(2, lock_waits=10, lock_wait_ms=100)
    after = Contention(5, lock_waits=14, lock_wait_ms=180)

    assert after.since(before) == Contention(3, lock_waits=4, lock_wait_ms=80)


def test_a_counter_a_database_lacks_stays_none() -> None:
    before = Contention(1, aborted_transactions=3)
    after = Contention(4, aborted_transactions=9)

    delta = after.since(before)

    assert delta.aborted_transactions == 6
    assert delta.lock_waits is None


def test_a_policy_without_attempts_is_rejected() -> None:
    with pytest.raises(InvalidValueError):
        RetryPolicy(max_attempts=0)
