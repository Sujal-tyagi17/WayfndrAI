import time
from functools import wraps
from typing import Callable, Any, Tuple

_CACHE = {}


def cached(ttl: int = 300):
    """Simple in-memory cache decorator with TTL (seconds)."""
    def deco(func: Callable[..., Any]):
        @wraps(func)
        def wrapper(*args, **kwargs):
            key = (func.__name__, args, tuple(sorted(kwargs.items())))
            entry = _CACHE.get(key)
            now = time.time()
            if entry:
                val, expires = entry
                if now < expires:
                    return val
            val = func(*args, **kwargs)
            _CACHE[key] = (val, now + ttl)
            return val
        return wrapper
    return deco
