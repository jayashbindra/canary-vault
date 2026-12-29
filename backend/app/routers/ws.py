"""Real-time WebSocket endpoints for Bank War Room and per-user Mutual Handshake/Leak streams."""

from __future__ import annotations

import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.ws_manager import ws_manager

router = APIRouter(tags=["Real-Time WebSockets"])


@router.websocket("/ws/bank/war-room")
async def ws_bank_war_room(websocket: WebSocket):
    await ws_manager.connect_bank(websocket)
    await websocket.send_text(
        json.dumps({"event": "CONNECTED", "channel": "bank_war_room"})
    )
    try:
        while True:
            raw = await websocket.receive_text()
            if raw.strip().lower() == "ping":
                await websocket.send_text(json.dumps({"event": "PONG"}))
    except WebSocketDisconnect:
        await ws_manager.disconnect_bank(websocket)
    except Exception:
        await ws_manager.disconnect_bank(websocket)


@router.websocket("/ws/user/{user_id}")
async def ws_user_channel(websocket: WebSocket, user_id: str):
    await ws_manager.connect_user(user_id, websocket)
    await websocket.send_text(
        json.dumps({"event": "CONNECTED", "channel": f"user:{user_id}"})
    )
    try:
        while True:
            raw = await websocket.receive_text()
            if raw.strip().lower() == "ping":
                await websocket.send_text(json.dumps({"event": "PONG"}))
    except WebSocketDisconnect:
        await ws_manager.disconnect_user(user_id, websocket)
    except Exception:
        await ws_manager.disconnect_user(user_id, websocket)
