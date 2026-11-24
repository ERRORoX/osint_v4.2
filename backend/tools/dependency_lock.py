"""Serialize first-run dependency installation across parallel OSINT tool requests."""
from functools import wraps
from threading import RLock

_INSTALL_LOCK = RLock()


def serialized_install(function):
    """Prevent concurrent pip operations from corrupting the shared interpreter."""
    @wraps(function)
    def wrapper(*args, **kwargs):
        with _INSTALL_LOCK:
            return function(*args, **kwargs)
    return wrapper
