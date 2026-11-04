"""The manifest of each pipeline run.

What: `RunManifestDto` records what a run did: inputs and their hashes, gates, artifacts, loads,
library versions, status and errors. It is written as JSON for every run.
Why: it is the evidence of reproducibility and of equivalence between the two databases.

- `InputFileDto`, `LoadRecordDto`: one input file, one load of one target.
- `RunStatus`: running, succeeded or failed.
- `LibraryVersions`: the libraries whose version can change a result.

Its supporting types live in `dtos/`, `enums/`.
"""
