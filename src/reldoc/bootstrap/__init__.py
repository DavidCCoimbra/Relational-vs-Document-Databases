"""Bootstrap: where the pieces of every layer are created and wired together.

What: the composition root of the application. It knows every concrete class (stores, loaders,
index managers) and hands them to the layers that only know the interfaces.
Why: no other layer creates its own dependencies, so each one can be tested with fakes. This is
why bootstrap sits above the domains and below the console.

- `Workbench`: both databases side by side, with the same pool size; closes all it opened.
- `EngineKitBase`: the factory of everything one database needs (store, loader, indexes...).
- `MySQLEngineKit`, `MongoEngineKit`: that factory for each database.
- `Bootstrap`: builds single pieces outside the console, for tests and scripts.

Its supporting types live in `abstracts/`.
"""
