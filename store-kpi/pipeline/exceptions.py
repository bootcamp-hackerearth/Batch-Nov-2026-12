class PipelineError(Exception):
    """Base class for exceptions in the pipeline."""
    pass

class FeedUnavailableError(PipelineError):
    """Exception raised when a required feed is unavailable."""
    pass

class FutureDateError(PipelineError):
    """Exception raised when the business date is in the future."""
    pass

class MissingDataError(PipelineError):
    """R-03: required data for a KPI did not arrive."""
    pass