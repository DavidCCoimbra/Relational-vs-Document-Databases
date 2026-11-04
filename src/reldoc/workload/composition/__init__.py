"""What both store implementations share.

What: `ComposedStoreBase` implements `IProbedStore` by delegating to a reader, a writer and a
probe. Each database only builds its three parts and says how to close.
Why: each part receives exactly the connections it needs, so none depends on attributes another
one sets, and each can be tested on its own.
"""
