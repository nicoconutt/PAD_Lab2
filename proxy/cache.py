# proxy/cache.py

import time
import threading


class CacheEntry:
    def __init__(self, body: bytes, content_type: str, status: int, ttl: float):
        self.body = body
        self.content_type = content_type
        self.status = status
        self.expire_at = time.time() + ttl

    def is_valid(self) -> bool:
        return time.time() < self.expire_at


class SimpleCache:
    def __init__(self, default_ttl: float = 10.0):
        self._store: dict[str, CacheEntry] = {}
        self._ttl = default_ttl
        self._lock = threading.Lock()

    def make_key(self, method: str, path: str) -> str:
        return f"{method.upper()} {path}"

    def get(self, method: str, path: str):
        key = self.make_key(method, path)
        with self._lock:
            entry = self._store.get(key)
            if entry and entry.is_valid():
                return entry
            if entry and not entry.is_valid():
                del self._store[key]
            return None

    def set(self, method: str, path: str, body: bytes, content_type: str, status: int):
        key = self.make_key(method, path)
        with self._lock:
            self._store[key] = CacheEntry(body, content_type, status, self._ttl)

    def invalidate_prefix(self, path_prefix: str):
        # simplu: ștergem entry-urile ale căror path începe cu prefixul
        with self._lock:
            to_delete = [
                k for k in self._store.keys()
                if k.split(" ", 1)[1].startswith(path_prefix)
            ]
            for k in to_delete:
                del self._store[k]
