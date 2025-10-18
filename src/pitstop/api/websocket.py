"""WebSocket manager for real-time migration updates."""

from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class WSConnectionManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self):
        # Map migration_id -> set of connected websockets
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        logger.info("websocket_manager_initialized")

    async def connect(self, websocket: WebSocket, migration_id: str):
        """Accept a new WebSocket connection."""
        await websocket.accept()

        if migration_id not in self.active_connections:
            self.active_connections[migration_id] = set()

        self.active_connections[migration_id].add(websocket)
        logger.info("websocket_connected", migration_id=migration_id,
                   connections=len(self.active_connections[migration_id]))

    def disconnect(self, websocket: WebSocket, migration_id: str):
        """Remove a WebSocket connection."""
        if migration_id in self.active_connections:
            self.active_connections[migration_id].discard(websocket)

            # Clean up empty sets
            if not self.active_connections[migration_id]:
                del self.active_connections[migration_id]

            logger.info("websocket_disconnected", migration_id=migration_id)

    async def send_update(self, migration_id: str, message: dict):
        """Send update to all connected clients for a migration."""
        if migration_id not in self.active_connections:
            return

        # Send to all connected clients
        disconnected = set()
        for websocket in self.active_connections[migration_id]:
            try:
                await websocket.send_json(message)
            except WebSocketDisconnect:
                disconnected.add(websocket)
            except Exception as e:
                logger.error("websocket_send_failed", error=str(e))
                disconnected.add(websocket)

        # Clean up disconnected clients
        for websocket in disconnected:
            self.disconnect(websocket, migration_id)

    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients."""
        all_connections = [
            ws for connections in self.active_connections.values()
            for ws in connections
        ]

        disconnected = []
        for websocket in all_connections:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.append(websocket)

        # Clean up disconnected
        for websocket in disconnected:
            # Find and remove from all migrations
            for migration_id in list(self.active_connections.keys()):
                if websocket in self.active_connections[migration_id]:
                    self.disconnect(websocket, migration_id)

    def get_connection_count(self, migration_id: str = None) -> int:
        """Get number of active connections."""
        if migration_id:
            return len(self.active_connections.get(migration_id, set()))

        return sum(len(conns) for conns in self.active_connections.values())


# Global connection manager instance
manager = WSConnectionManager()
