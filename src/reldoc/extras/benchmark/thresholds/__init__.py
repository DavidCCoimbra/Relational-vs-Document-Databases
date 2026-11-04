"""The batch sizes and parse cutoffs the loaders use.

What: `ThresholdMeasurement` runs `ParseSweep` (when parsing the credits in parallel pays, and in
what chunks) and `BatchSizeSweep` (a `BatchSampleDto` per load), and picks with `ScaleChoice`
the value with the lowest median. The outcome is a `ThresholdOutcomeDto`.
Why: the values are measured on the machine of the study, not guessed. A sweep takes hours at
the larger levels, so its progress is saved after every sample.

Its supporting types live in `dtos/`.
"""
