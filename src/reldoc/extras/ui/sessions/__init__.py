"""The sessions a level left in `data/manifests`, and the reports of one of them.

What: `SessionCatalog` finds the session folders and reads their steps and logs; `SessionReports`
reads the newest report of each kind in one session, as tables; `CodeArchive` reads the code
each session ran and what changed between two.
Why: the session name ties every report of a level together; the pages only ask for tables.
"""
