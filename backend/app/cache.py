"""Ephemeral TTL cache with Redis backend and automatic in-memory fallback."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)


class EphemeralStore:
    """Stores short-lived handshake codes, WebAuthn challenges, and rate counters.

    Uses Redis when REDIS_URL is configured and reachable; otherwise seamlessly
    falls back to an asyncio-safe in-memory TTL dictionary.
    """

    def __init__(self) -> None:
        self._memory: dict[str, tuple[str, float]] = {}
        self._lock = asyncio.Lock()
        self._redis: Any = None
        self.mode: str = "memory"

    async def connect(self) -> None:
        settings = get_settings()
        if not settings.redis_url:
            self.mode = "memory"
            return
        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(settings.redis_url, decode_responses=True)
            await client.ping()
            self._redis = client
            self.mode = "redis"
            logger.info("Connected to Redis ephemeral store.")
        except Exception as exc:
            logger.warning("Redis unavailable (%s); falling back to in-memory TTL store.", exc)
            self._redis = None
            self.mode = "memory"

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None

    async def _prune_expired(self) -> None:
        now = time.monotonic()
        expired = [k for k, (_, exp) in self._memory.items() if exp <= now]
        for k in expired:
            self._memory.pop(k, None)

    async def set_ex(self, key: str, value: str, ttl_seconds: int) -> None:
        if self._redis is not None:
            await self._redis.setex(key, max(1, ttl_seconds), value)
            return
        async with self._lock:
            await self._prune_expired()
            self._memory[key] = (value, time.monotonic() + max(1, ttl_seconds))

    async def set_json(self, key: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        await self.set_ex(key, json.dumps(payload), ttl_seconds)

    async def get(self, key: str) -> str | None:
        if self._redis is not None:
            return await self._redis.get(key)
        async with self._lock:
            item = self._memory.get(key)
            if item is None:
                return None
            val, exp = item
            if exp <= time.monotonic():
                self._memory.pop(key, None)
                return None
            return val

    async def get_json(self, key: str) -> dict[str, Any] | None:
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def delete(self, key: str) -> None:
        if self._redis is not None:
            await self._redis.delete(key)
            return
        async with self._lock:
            self._memory.pop(key, None)

    async def clear_memory(self) -> None:
        async with self._lock:
            self._memory.clear()


store = EphemeralStore()
