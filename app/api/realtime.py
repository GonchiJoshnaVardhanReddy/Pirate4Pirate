from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.realtime import realtime_hub, utc_now_iso

router = APIRouter(tags=["realtime"])


@router.websocket("/ws/events")
async def ws_events(websocket: WebSocket) -> None:
    await _handle_websocket(websocket, channels={"events"})


@router.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket) -> None:
    await _handle_websocket(websocket, channels={"alerts"})


@router.websocket("/ws/live")
async def ws_live(websocket: WebSocket) -> None:
    await _handle_websocket(websocket, channels={"events", "alerts"})


async def _handle_websocket(websocket: WebSocket, channels: set[str]) -> None:
    try:
        await realtime_hub.connect(websocket, channels=channels)
    except ValueError:
        await websocket.close(code=1008)
        return

    try:
        while True:
            message = await websocket.receive_text()
            if message.strip().lower() == "ping":
                await websocket.send_json({"type": "pong", "timestamp": utc_now_iso()})
    except WebSocketDisconnect:
        realtime_hub.disconnect(websocket)
    except Exception:
        realtime_hub.disconnect(websocket)
