import time
from collections import defaultdict
from config.security import RATE_LIMIT_PER_MINUTE
from core.exceptions import RateLimitExceeded

_hits = defaultdict(list)

def check(user_id: int, limit: int = RATE_LIMIT_PER_MINUTE):
    now = time.time()
    window = _hits[user_id]
    _hits[user_id] = [t for t in window if now - t < 60]
    if len(_hits[user_id]) >= limit:
        raise RateLimitExceeded("Too many requests")
    _hits[user_id].append(now)
