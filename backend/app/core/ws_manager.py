"""In-process WebSocket room manager for Bank War Room and per-user live channels."""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Manages active WebSocket connections for real-time bank & citizen events."""

    def __init__(self) -> None:
        self._bank_room: set[WebSocket] = set()
        self._user_rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect_bank(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._bank_room.add(websocket)

    async def disconnect_bank(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._bank_room.discard(websocket)

    async def connect_user(self, user_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._user_rooms[user_id].add(websocket)

    async def disconnect_user(self, user_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            room = self._user_rooms.get(user_id)
            if room is not None:
                room.discard(websocket)
                if not room:
                    self._user_rooms.pop(user_id, None)

    @staticmethod
    def _build_envelope(event: str, data: dict[str, Any]) -> str:
        return json.dumps(
            {
                "event": event,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": data,
            },
            default=str,
        )

    async def broadcast_bank(self, event: str, data: dict[str, Any]) -> int:
        message = self._build_envelope(event, data)
        async with self._lock:
            targets = list(self._bank_room)
        sent = 0
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(message)
                sent += 1
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._bank_room.discard(ws)
        return sent

    async def send_user(self, user_id: str, event: str, data: dict[str, Any]) -> int:
        message = self._build_envelope(event, data)
        async with self._lock:
            targets = list(self._user_rooms.get(user_id, set()))
        sent = 0
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(message)
                sent += 1
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                room = self._user_rooms.get(user_id)
                if room is not None:
                    for ws in dead:
                        room.discard(ws)
        return sent

    def connection_counts(self) -> dict[str, int]:
        return {
            "bank_war_room": len(self._bank_room),
            "user_clients": sum(len(s) for s in self._user_rooms.values()),
        }


ws_manager = WebSocketManager()
