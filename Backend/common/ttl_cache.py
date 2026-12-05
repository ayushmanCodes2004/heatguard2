"""A small, thread-safe, bounded in-process TTL cache.

This cache is intended to reduce duplicate public-provider requests in a
single application process. It is not a distributed cache and is not shared
between workers or replicas.
"""

from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from time import monotonic
from typing import Hashable, Any


class TTLCache:
    def __init__(self) -> None:
        self._entries: OrderedDict[Hashable, tuple[float, Any]] = OrderedDict()
        self._lock = RLock()

    def get(self, key: Hashable) -> Any | None:
        now = monotonic()
        with self._lock:
            item = self._entries.get(key)
            if item is None:
                return None
            expires_at, value = item
            if expires_at <= now:
                del self._entries[key]
                return None
            self._entries.move_to_end(key)
            return deepcopy(value)

    def set(
        self,
        key: Hashable,
        value: Any,
        *,
        ttl_seconds: float,
        max_entries: int,
    ) -> None:
        if ttl_seconds <= 0 or max_entries <= 0:
            return
        expires_at = monotonic() + ttl_seconds
        with self._lock:
            self._purge_expired(monotonic())
            self._entries[key] = (expires_at, deepcopy(value))
            self._entries.move_to_end(key)
            while len(self._entries) > max_entries:
                self._entries.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def _purge_expired(self, now: float) -> None:
        expired = [
            key for key, (expires_at, _value) in self._entries.items()
            if expires_at <= now
        ]
        for key in expired:
            self._entries.pop(key, None)
