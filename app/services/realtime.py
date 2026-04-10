from __future__ import annotations

from datetime import datetime, timezone

from fastapi import WebSocket


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class RealtimeHub:
    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = {
            "events": set(),
            "alerts": set(),
        }

    async def connect(self, websocket: WebSocket, channels: set[str]) -> None:
        self._validate_channels(channels)
        await websocket.accept()
        for channel in channels:
            self._channels[channel].add(websocket)
        await websocket.send_json(
            {
                "type": "connection.ready",
                "timestamp": utc_now_iso(),
                "channels": sorted(channels),
            }
        )

    def disconnect(self, websocket: WebSocket) -> None:
        for sockets in self._channels.values():
            sockets.discard(websocket)

    async def broadcast_event(self, payload: dict) -> None:
        await self._broadcast(
            channel="events",
            message_type="event.created",
            payload=payload,
        )

    async def broadcast_alert(self, payload: dict) -> None:
        await self._broadcast(
            channel="alerts",
            message_type="alert.created",
            payload=payload,
        )

    async def _broadcast(self, channel: str, message_type: str, payload: dict) -> None:
        self._validate_channels({channel})
        recipients = list(self._channels[channel])
        stale_connections: list[WebSocket] = []

        message = {
            "type": message_type,
            "channel": channel,
            "timestamp": utc_now_iso(),
            "payload": payload,
        }

        for websocket in recipients:
            try:
                await websocket.send_json(message)
            except Exception:
                stale_connections.append(websocket)

        for websocket in stale_connections:
            self.disconnect(websocket)

    def _validate_channels(self, channels: set[str]) -> None:
        invalid = channels - set(self._channels.keys())
        if invalid:
            raise ValueError(f"Unsupported channel(s): {', '.join(sorted(invalid))}")


realtime_hub = RealtimeHub()
