# proxy/balancer.py

import threading


class RoundRobinBalancer:
    def __init__(self, backends: list[str]):
        if not backends:
            raise ValueError("Backends list cannot be empty")
        self.backends = backends
        self._lock = threading.Lock()
        self._index = 0

    def next_backend(self) -> str:
        with self._lock:
            backend = self.backends[self._index]
            self._index = (self._index + 1) % len(self.backends)
            return backend
