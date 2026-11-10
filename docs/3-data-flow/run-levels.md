# Run levels

Six levels, each answering a bigger question. **They are independent:** each is a complete
recipe for its own question, and none runs the ones below it.

- Levels 1 and 2 are the core, and run on any machine.
- Levels 3 to 6 are extras, meant for a Linux machine with the native Docker engine.

| Level | Question | Steps (in short) | Time |
|---|---|---|---|
| **0. Quick** | Just what the assignment asks | rebuild (with verify), time, optimize, time; 10 runs each, no answers or figures | ~4 min |
| **1. Class** | Does it work, and what does each query and write cost? | rebuild, answers, time, optimize, answers, time | minutes |
| **2. Assignment** | Everything, before and after optimizing | rebuild, 5 loads, verify; storage, plans, answers, time, concurrency; index groups and improvements (also writes only); optimize; the same again; verify | about 1 h |
| **3. Fair method** | Are the numbers trustworthy? | level 2's measurements with a preflight check, settling, the database's CPU, more blocks, the lost update, pinned cores | about 3 h |
| **4. Each engine at its best** | Did each database get a fair setup? | the batch-size sweep, ingestion benchmarks, bulk loads, index build times | about 2 h |
| **5. Robustness** | Do the conclusions survive other conditions? | another sample seed, drift and a cold cache, durability settings, 1/2/4 cores, bridge vs host network | about 4 h |
| **6. Scale** | Do they hold as the data grows? | level 3 at 1M, 10M and full, each with its own batch-size sweep | many hours |

The exact steps are in [`scripts/run.sh`](../../scripts/run.sh) (levels 1–2) and
[`scripts/extras/levels.sh`](../../scripts/extras/levels.sh) (levels 3–6). To list a level's steps
without running them:

```sh
RUN_DRY=1 scripts/run.sh 2
```

Every level ends with two more steps: `98-summary` and `99-figures`. See [reports](reports.md).

## Sessions

Each run of a level is a **session**, named `<UTC time>_level-N_<code version>`, for example
`2026_11_04_213835_level-1_e1b32dcf9dff`.

- **Folder:** `data/manifests/<session>/`. It holds `progress.log`, one log per step, a `.done`
  mark per finished step, and a `finished` mark at the end.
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

## All of them: `make level-full`

`make level-full` runs levels 1 to 6 in order, each with its own session and results. The
campaign is a session too (`level-full`, in `scripts/run_full.sh`): run it again after a stop and
it skips the levels that finished and resumes the one that did not, from its own step. `MAX=5`
stops after level 5 without closing the campaign, so a later `make level-full` goes on with
level 6. Levels 3 to 6 need the Linux machine, so on a Mac it stops after level 2.

Every level that times the queries times them twice in the same session, apart (level 0 does not),
and the summary's "Repeated timings" section compares the two medians and marks any that moved more
than 10%. From level 2 up each timing takes 100 measured runs instead of 30 (30 at 10M and full rows
in level 6, where the baseline R10 alone would take hours).

Every level checks the answers: levels 1 and 2 run `answers` before and after optimizing, and the
fair method of levels 3 and 6 does too, once per data level in level 6.

## Levels 3–6 on Linux

They check that Docker runs on the native engine with Docker Desktop closed
([`scripts/extras/lib/linux.sh`](../../scripts/extras/lib/linux.sh)). They pin the databases to
chosen cores, refuse cores the client also uses, and take the batch sizes from the latest sweep
of the same data level.
