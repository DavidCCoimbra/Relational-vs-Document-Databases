"""A run of a command as a trace through the layers, sent to Jaeger (only with MONITORING=1).

What: `LayerTracing` wraps, for one run, the methods every layer's contracts declare (extractors,
transformers, loaders, stores, measurements, index managers, verify readers) and a few classes
that drive them (the pipeline, the gates, the verifier), each call a span named after its class
and tagged with its layer. The command is the root span; the spans go to Jaeger over OTLP.
Why: the walkthrough shows how a command crosses the layers; a trace shows a real run doing it,
with how long each class took. The wrapping happens at run time and only when watched, so the
core code carries no tracing and an official run is untouched.
"""
