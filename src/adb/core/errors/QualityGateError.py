from adb.core.errors.PipelineError import PipelineError


class QualityGateError(PipelineError):
    """A quality gate failed: the pipeline stops before propagating invalid data."""
