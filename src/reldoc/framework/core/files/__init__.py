"""Saving a record to disk.

What: `JsonFile` writes a dict as indented JSON, creating the folder, with dates and paths as
text. `RecordName` puts the UTC time first (`2026_11_04_201914_time-100k`), as Laravel's migrations
do, so a plain listing reads in the order things happened.
Why: manifests and reports are plain data (DTOs); writing them is a separate job, done the same
way everywhere.
"""
