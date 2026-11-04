from __future__ import annotations

import threading

from reldoc.workload.concurrency.ConflictCounter import ConflictCounter
from reldoc.workload.concurrency.Contention import Contention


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
