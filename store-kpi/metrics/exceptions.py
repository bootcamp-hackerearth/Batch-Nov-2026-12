class KPIError(Exception):
    """Base exception for KPI-related errors."""
    pass

class UnsupportedKPISource(KPIError):
    pass

class StoreMismatchError(KPIError):
    pass