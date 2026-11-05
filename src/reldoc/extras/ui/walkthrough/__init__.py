"""A run of a command, step by step through the layers, to learn how the code is connected.

What: `Walkthroughs` describes the main commands (`rebuild`, `time`, `answers`, `optimize`, a
write) as `WalkStepDto`s: the class at work, its package, what it does and why, and the method
behind it. `WalkDiagram` draws the layers as a Graphviz graph, the current step lit, the ones
before it dimmed.
Why: the docs show each flow at once; walking it one class at a time, with the real code next
to it, is how someone new learns where everything happens.

Its supporting types live in `dtos/`.
"""
