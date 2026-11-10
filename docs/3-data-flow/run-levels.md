# Run levels

Six levels, each answering a bigger question. **They are independent:** each is a complete
recipe for its own question, and none runs the ones below it.

- Levels 0 to 2 are the core, and run on any machine.
- Levels 3 to 5 are extras, meant for a Linux machine with the native Docker engine.

| Level | Question | Steps (in short) | Time |
|---|---|---|---|
| **0. Quick** | Just what the assignment asks | rebuild (with verify), time, optimize, time; 30 runs each, no answers check | ~6 min |
| **1. Class** | Does it work, and what does each query and write cost? | rebuild, answers, time, optimize, answers, time | minutes |
| **2. Assignment** | Everything, before and after optimizing | rebuild, 30 loads, verify; storage, plans, answers, time, concurrency; index groups and improvements (also writes only); optimize; the same again; every index group timed at once (`time --label every-group`); verify | about 1.5 h |
| **3. Fair method** | Are the numbers trustworthy? | level 2's measurements with a preflight check, settling, the database's CPU, more blocks, the lost update, pinned cores | about 3 h |
| **4. Loading** | Which batch size, and how much does a parallel load gain in each database? | rebuild, preflight, each batch size with one worker, 30 loads each (`bench-batches`), sequential against parallel loads interleaved, 30 blocks (`bench-ingest`), verify | about 4.5 h |
| **5. Robustness** | Do the conclusions survive other conditions? | another sample seed (7), and each layer of durability on the writes | about 3.5 h |

The exact steps are in [`scripts/run.sh`](../../scripts/run.sh) (levels 0–2) and
[`scripts/extras/levels.sh`](../../scripts/extras/levels.sh) (levels 3–5). To list a level's steps
without running them:

```sh
RUN_DRY=1 scripts/run.sh 2
```

Every level ends with one more step: `98-summary`. See [reports](reports.md).

## Sessions

Each run of a level is a **session**, named `<UTC time>_level-N_<code version>`, for example
`2026_11_04_213835_level-1_e1b32dcf9dff`.

- **Folder:** `data/manifests/<session>/`. It holds `plan.txt` (every step of the level, written
  when it starts), `progress.log`, one log per step, a `.done` mark per finished step, and a
  `finished` mark at the end.
- **Code version:** a hash of every file that can change a result
  ([`scripts/code_version.sh`](../../scripts/code_version.sh)). The tree itself is archived once
  per version in `data/code/<time>_<version>.tar.gz`.
- **Tagging:** `run.sh` exports the session name as `RELDOC_SESSION`, so every report the steps
  write records its session. The summary never mixes two sessions.
- **Other seed:** a sample seed other than 42 adds `-s<seed>` to the name.

## Resuming

The steps live in [`scripts/lib/measure.sh`](../../scripts/lib/measure.sh). A step whose `.done`
mark exists is skipped.

- **A run that stopped halfway** (no `finished` mark) is resumed by the next run of the same
  level with the same code version, from its first unfinished step.
- **A finished run is never resumed.** Running the level again starts a new session, and the old
  one stays as history.
- **`FRESH=1`** (`make level-1 FRESH=1`) starts a new session even after a stop.
- **Changing the code** changes the version, so the next run is a new session.

## Progress: `make status`

Each step prints where the level is when it starts, and the same line goes into `progress.log`,
stamped with the UTC date and time:

```
2026-11-10 14:02:10  start  14-concurrency-baseline  [11/22] 45% · eta ~28m
```

`make status` shows more, read-only, from a second terminal
([`scripts/status.py`](../../scripts/status.py)):

```
session   2026_11_10_141200_level-2_5dc820191ad7
progress  [##################......................] 45.5%  10 done, 0 failed, 12 left of 22
now       14-concurrency-baseline (started 3m 10s ago)
elapsed   24m 05s
eta       ~28m, around 15:52 UTC (from 2026_11_05_151850_level-2_0a66a68886fc)
last      13-time-baseline done in 4m 12s
```

```mermaid
flowchart LR
    IN(["entry: make level-N"]):::entry --> PLAN["run.sh writes plan.txt<br/>every step, in order"]
    PLAN --> STEP["step(): start, done, failed<br/>into progress.log, a .done mark"]
    STEP --> ST["scripts/status.py<br/>plan vs .done marks"]
    REF[("last finished session<br/>of the same level")] -->|"how long each step took"| ST
    ST --> OUT1(["exit: the line each step prints"]):::exit
    ST --> OUT2(["exit: make status"]):::exit
    classDef entry fill:#d6f5d6,stroke:#2e7d32
    classDef exit fill:#ffe0b2,stroke:#e65100
```

- **Time left:** each remaining step takes as long as it took in the last finished session of
  the same level; without one, the mean of the steps done so far. Steps differ a lot (`verify`
  takes seconds, `time` minutes), so the first is far closer.
- **Old sessions** have no `plan.txt`: their steps come from the log, and they show as finished.

## All of them: `make level-full`

`make level-full` runs levels 1 to 5 in order, each with its own session and results. The
campaign is a session too (`level-full`, in `scripts/run_full.sh`): run it again after a stop and
it skips the levels that finished and resumes the one that did not, from its own step. `MAX=2`
stops after level 2 without closing the campaign, so a later `make level-full` goes on with
level 3. Levels 3 to 5 need the Linux machine: on any other machine levels 1 and 2 run, and level 3 stops
at its first check, because Docker is not on the native engine.

Every level that times the queries times them twice in the same session, apart (level 0 does not),
and the summary's "Repeated timings" section compares the two medians and marks any that moved more
than 10%. From level 2 up each timing takes 100 measured runs instead of 30.

Every level from 1 up checks the answers (level 0 only times): levels 1 and 2 run `answers` before and after optimizing, and the
fair method of level 3 does too.

## Levels 3–5 on Linux

They check that Docker runs on the native engine with Docker Desktop closed
([`scripts/extras/lib/linux.sh`](../../scripts/extras/lib/linux.sh)). They pin the databases to
chosen cores and refuse cores the client also uses. Every load uses the fixed batch sizes in
`AppSettings`, chosen by a measurement of each batch size (`make bench-batches`, part of level 4).
