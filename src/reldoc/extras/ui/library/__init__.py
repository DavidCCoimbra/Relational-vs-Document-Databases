"""The project's own documents and diagrams, read inside the results app.

What: `DocLibrary` lists the pages of `docs/` and the README of every package, and splits a page
into Markdown and Mermaid blocks, with its links turned into links of the app. `MermaidView` draws
a Mermaid diagram in the page. `UmlModel` reads every class of `src/reldoc` from the code (its
kind, parents, members and what its constructor takes) and `UmlDiagram` draws one package of it
as a Mermaid class diagram.
Why: the docs and the diagrams are read where the results are; and a class diagram generated from
the code can never fall behind it.
"""
