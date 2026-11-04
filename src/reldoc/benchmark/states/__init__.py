"""The same cycle before and after each change.

What: a `StateChangeBase` says what the states are and how to move between them:
`IndexStateChange` adds index groups, `ImprovementStateChange` adds the query and schema
improvements on top of the kept groups. `StateMeasurement` runs `RunPlanDto` over every state,
with a warmup after each change, keeps a `StateRunDto` per run and summarizes them with
`StateSummarizer` (`StateSummaryDto`) into a `StateOutcomeDto`. A `State` is the tuple of what is
in place. After each state's runs, `CatalogWritesMeasurement` adds and removes reserved movies
with the same cast in both databases, since the client mix never writes movies.
Why: only what the change touches should differ between the measurements; the databases are
always restored at the end.

Its supporting types live in `abstracts/`, `dtos/`.
"""
