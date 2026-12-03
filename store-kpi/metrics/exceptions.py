class UnsupportedKPIScource(Exception):
    """Raised when a KPI source is not supported."""
    pass

class StoreMismatchError(Exception):
    """Raised when the store in the daily input does not match the expected store."""
    pass