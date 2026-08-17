"""Persistently track articles already sent (SQLite-backed, no deps)."""

from __future__ import annotations

import json
import logging
import os
import threading

logger = logging.getLogger(__name__)


class SeenStore:
    """Thread-safe key/value store that remembers previously sent article keys."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.RLock()
        self._keys: set[str] = set()
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self._load()

    def _load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                self._keys = {str(k) for k in data}
        except FileNotFoundError:
            self._keys = set()
        except json.JSONDecodeError as exc:
            logger.warning("Corrupt seen db %s, starting fresh: %s", self.path, exc)
            self._keys = set()

    def _save(self) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(sorted(self._keys), f, ensure_ascii=False)
        os.replace(tmp, self.path)

    def is_seen(self, key: str) -> bool:
        with self._lock:
            return key in self._keys

    def filter_unseen(self, keys: list[str]) -> list[str]:
        with self._lock:
            return [k for k in keys if k not in self._keys]

    def mark_seen(self, keys: list[str]) -> None:
        with self._lock:
            self._keys.update(keys)
            self._save()

    def count(self) -> int:
        with self._lock:
            return len(self._keys)
