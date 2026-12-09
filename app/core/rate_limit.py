"""Per-process token-bucket limiter; not a distributed quota mechanism."""

import math
import threading
import time

_lock = threading.Lock()
_buckets: dict[str, tuple[float, float]] = {}


def consume(key: str, *, per_minute: int, capacity: int | None = None) -> int | None:
    """Return None when allowed, otherwise seconds until one token is available."""
    rate = max(1, per_minute) / 60.0
    limit = float(capacity or max(1, per_minute))
    now = time.monotonic()
    with _lock:
        tokens, last = _buckets.get(key, (limit, now))
        tokens = min(limit, tokens + (now - last) * rate)
        if tokens >= 1:
            _buckets[key] = (tokens - 1, now)
            if len(_buckets) > 10000:
                cutoff = now - 3600
                for stale_key, (_, updated) in list(_buckets.items()):
                    if updated < cutoff:
                        _buckets.pop(stale_key, None)
            return None
        _buckets[key] = (tokens, now)
        return max(1, math.ceil((1 - tokens) / rate))
