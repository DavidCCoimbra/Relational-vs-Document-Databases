"""What each report saves about the run and the machine it ran on.

What: `MeasurementReport` writes a report with a header (`EnvironmentSnapshot`, the engine state
from `EngineStateReader`) and its status, even when the run fails; `ManifestFile` saves any JSON
manifest. `DatabaseCpuMeter` reads each database container's CPU from its cgroup.
`PreflightChecker` returns a `PreconditionDto` per condition an official run needs.
Why: a number without the machine, the code version and the engine state behind it cannot be
checked or repeated. The CPU is read per container, so the database's work is told apart from
the client's.
"""
