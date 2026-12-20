import threading
import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    def __init__(self, max_calls, window_seconds, clock=time.monotonic):
        self.max_calls = max_calls
        self.window = window_seconds
        self._clock = clock
        self._hits = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, hits, now):
        while hits and now - hits[0] >= self.window:
            hits.popleft()

    def allow(self, key):
        with self._lock:
            now = self._clock()
            hits = self._hits[key]
            self._trim(hits, now)
            if len(hits) >= self.max_calls:
                return False
            hits.append(now)
            return True

    def retry_after(self, key):
        with self._lock:
            now = self._clock()
            hits = self._hits[key]
            self._trim(hits, now)
            if len(hits) < self.max_calls:
                return 0
            return max(1, int(self.window - (now - hits[0])) + 1)
