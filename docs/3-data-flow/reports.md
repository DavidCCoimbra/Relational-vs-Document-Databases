# Reports and results

Every measurement leaves two kinds of output:
- **`data/manifests/`**: complete JSON reports, made to check and repeat a measurement;
- **`data/results/`**: readable Markdown and charts, made for the class and the written report.

```mermaid
flowchart LR
    S[steps of a level] -->|one JSON each| M[(data/manifests)]
    M --> SH[ReportShelf<br/>one session]
    SH --> SUM[make summary] --> MD[results/session.md]
    SH --> FIG[make figures] --> F[results/session-figures/]
    A[make answers] --> AMD[results/session-answers*.md]
```

## Names: the time first

Every record name starts with the UTC time, `YYYY_MM_DD_HHMMSS_<what>`
([`RecordName`](../../src/reldoc/framework/core/files/RecordName.py)). A plain directory listing
therefore reads in the order things happened. A session, its results and its code archive share
the same time and code version.

## `data/manifests/`

| File | Written by | Holds |
|---|---|---|
| `<time>_etl_<id>.json` | the ETL | inputs and hashes, gates, Parquet files, load times and counts; see [pipeline](pipeline.md) |
| `<time>_verify.json` | `make verify` | each check with its result and detail |
| `<time>_<kind>-<level>.json` | each measurement: `time`, `answers`, `plans`, `storage`, `concurrency`, `indexes`, `improvements`, … | see below |
| `<session>/` | `scripts/run.sh` | `progress.log`, one log per step, the `.done` and `finished` marks; see [run levels](run-levels.md) |

Every measurement report has the same header
([`MeasurementReport`](../../src/reldoc/benchmark/reporting/MeasurementReport.py)):
- the data level, the seeds and the code version;
- the session and whether monitoring was on;
- the parameters, such as the inputs and the improvements in use;
- the machine and the state of both databases (indexes, sizes), before and after.

Its status is `running` while it works, then `succeeded` or `failed`, with the error. A failed
report is kept but never read by the summary.

You can delete the manifests freely: they are records, not inputs.

## `data/results/`

Each level ends with:

- **`<session>.md`**: the tables, both databases side by side.
  [`ResultsSummary`](../../src/reldoc/benchmark/summary/ResultsSummary.py) writes it from the
  newest report of each kind in the session:
  - load times;
  - equivalence checks;
  - whether the answers are the same;
  - the time of each query and write, before and after, with how much faster;
  - storage, concurrency, and the index and improvement states.

  It says which session it read, and it marks runs that had monitoring on.
- **`<session>-figures/`**: the same as charts, in PDF for the report and PNG
  ([`ResultsFigures`](../../src/reldoc/benchmark/figures/ResultsFigures.py)).
- **`<session>-answers.md`** and **`<session>-answers-optimized.md`**: what R1–R9 returned in each
  database ([`AnswersMarkdown`](../../src/reldoc/benchmark/answers/AnswersMarkdown.py)). When both
  agree, the answer is shown once; when they differ, MySQL and MongoDB are shown side by side. A
  level stops if any answer differs.

## Redoing the readable files

- `make summary` and `make figures` rebuild them at any time from the newest session.
  `ARGS="--session <name>"` picks another session, and `--out` picks the file or folder.
- Run on their own, they write `<time>_summary.md` and `<time>_figures/`.
- `make answers` run on its own writes `<time>_answers.md`.

How a session is chosen ([`ReportShelf`](../../src/reldoc/benchmark/summary/ReportShelf.py)):
- with no session given, it takes the newest report that has one;
- it reads only reports from that session that succeeded;
- of each kind, it takes the newest.

## Cleaning up

`make clean` deletes `data/manifests/*`, `data/results/*`, `data/code/*` and `logs/*`. It keeps
the CSVs and the Parquet: the Parquet is rebuilt by every `make rebuild`, and the CSVs are the
checked input.
