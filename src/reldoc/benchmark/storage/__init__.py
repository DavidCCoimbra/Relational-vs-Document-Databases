"""The space data and indexes take.

What: `StorageMeasurement` refreshes the statistics and saves the sizes in a `StorageOutcomeDto`.
Why: MySQL only reports current sizes after the statistics are refreshed, so both are refreshed
the same way.

Its supporting types live in `dtos/`.
"""
