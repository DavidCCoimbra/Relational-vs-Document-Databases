# ruff: noqa: T201 - a command-line check: it reports by printing
"""Every CPU must compute the same answer: a quick test for a degraded or unstable core.

Each logical CPU runs the same deterministic work (SHA-256 chains, floating point, big integers),
pinned to it: first one at a time, to compare speeds, then all at once and hot, to catch errors
under load. A healthy CPU gives one answer everywhere; a wrong answer or a crash names the core.
It finds gross faults in minutes, not rare ones: for those, run stress-ng or y-cruncher for hours.

Run: python3 scripts/extras/cpu_check.py [--rounds N]   (Linux; or: make cpu-check)
"""

from __future__ import annotations

import argparse
import hashlib
import math
import multiprocessing as mp
import os
import statistics
import sys
import time
from pathlib import Path

SLOW_FACTOR = 1.15


def work(rounds: int) -> str:
    digest = hashlib.sha256(b"reldoc").digest()
    total = 0.0
    number = 3
    for i in range(rounds):
        for _ in range(2_000):
            digest = hashlib.sha256(digest).digest()
        for j in range(1, 20_000):
            total += math.sin(j * 0.001 + i) * math.sqrt(j) / (1.0 + math.cos(j * 0.0007) ** 2)
        number = pow(number, 65_537, (1 << 4096) - 159)
    return hashlib.sha256(digest + repr(total).encode() + str(number).encode()).hexdigest()


def pinned(cpu: int, rounds: int, results: mp.Queue) -> None:
    try:
        os.sched_setaffinity(0, {cpu})
        start = time.perf_counter()
        answer = work(rounds)
        results.put((cpu, answer, time.perf_counter() - start, None))
    except Exception as error:  # noqa: BLE001 - reported per core
        results.put((cpu, None, None, repr(error)))


type Outcome = tuple[str | None, float | None, str | None]


def run(cpus: list[int], rounds: int, *, together: bool) -> dict[int, Outcome]:
    results: mp.Queue = mp.Queue()
    found: dict[int, Outcome] = {}
    batches = [cpus] if together else [[cpu] for cpu in cpus]
    for batch in batches:
        workers = [mp.Process(target=pinned, args=(cpu, rounds, results)) for cpu in batch]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
            if worker.exitcode not in (0, None):
                cpu = batch[workers.index(worker)]
                found[cpu] = (None, None, f"process died, exit code {worker.exitcode}")
        while not results.empty():
            cpu, answer, seconds, error = results.get()
            found.setdefault(cpu, (answer, seconds, error))
    return found


def kinds(cpus: list[int]) -> dict[int, str]:
    members: dict[str, set[int]] = {}
    for name, label in (("cpu_core", "P"), ("cpu_atom", "E")):
        path = Path(f"/sys/devices/{name}/cpus")
        if path.exists():
            members[label] = expand(path.read_text().strip())
    return {
        cpu: next((label for label, group in members.items() if cpu in group), "?") for cpu in cpus
    }


def expand(text: str) -> set[int]:
    cpus: set[int] = set()
    for part in filter(None, text.split(",")):
        low, _, high = part.partition("-")
        cpus.update(range(int(low), int(high or low) + 1))
    return cpus


def _check_alone(cpus: list[int], rounds: int, reference: str) -> list[str]:
    alone = run(cpus, rounds, together=False)
    groups = kinds(cpus)
    print("one at a time (speed and answer):")
    times: dict[str, list[float]] = {}
    for cpu in cpus:
        _, seconds, _ = alone[cpu]
        if seconds is not None:
            times.setdefault(groups[cpu], []).append(seconds)
    bad: list[str] = []
    for cpu in cpus:
        answer, seconds, error = alone[cpu]
        group = groups[cpu]
        median = statistics.median(times.get(group, [1.0]))
        mark = "ok"
        if error or answer != reference:
            mark = f"WRONG ({error or 'different answer'})"
            bad.append(f"CPU {cpu}: {mark}, alone")
        elif seconds is not None and seconds > median * SLOW_FACTOR:
            mark = f"slow ({seconds / median:.2f}x the {group}-core median)"
            bad.append(f"CPU {cpu}: {mark}")
        print(f"  CPU {cpu:>2} {group}-core  {seconds or 0:6.2f} s  {mark}")
    return bad


def _check_together(cpus: list[int], rounds: int, hot: int, reference: str) -> list[str]:
    print(f"\nall at once, hot, {hot} passes:")
    bad: list[str] = []
    for npass in range(1, hot + 1):
        together = run(cpus, rounds, together=True)
        wrong = [cpu for cpu in cpus if together[cpu][2] or together[cpu][0] != reference]
        print(f"  pass {npass}: {'all agree' if not wrong else 'WRONG on CPUs ' + str(wrong)}")
        bad.extend(f"CPU {cpu}: wrong answer under load, pass {npass}" for cpu in wrong)
    return bad


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--rounds", type=int, default=2000, help="work per CPU (2000: about 5 s on a P-core)"
    )
    parser.add_argument("--hot", type=int, default=3, help="all-at-once passes")
    parser.add_argument("--cpus", help="only these CPUs, like 12,13 or 0-7 (default: every one)")
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        print("Linux only: it pins one process per CPU")
        return 2
    cpus = sorted(expand(args.cpus) if args.cpus else os.sched_getaffinity(0))
    reference = work(args.rounds)
    print(f"{len(cpus)} CPUs, reference answer {reference[:16]}…\n")

    bad = _check_alone(cpus, args.rounds, reference)
    bad += _check_together(cpus, args.rounds, args.hot, reference)

    print()
    if bad:
        print("PROBLEMS:\n  " + "\n  ".join(bad))
        return 1
    print("every CPU gave the same answer, alone and under load; speeds are consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
