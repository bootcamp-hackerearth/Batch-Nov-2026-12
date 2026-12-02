import functools
import logging
import time

logger = logging.getLogger(__name__)

# functools.wraps is used to preserve the original function's metadata (like its name and docstring) 

def timed(func):
    """Log how long a function took."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            logger.info("%s took %.3fs", func.__qualname__, time.perf_counter() - start)
    return wrapper