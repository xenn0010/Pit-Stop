"""Simple in-memory pub/sub message bus for agent coordination."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Awaitable, Callable, Dict, List

from .events import Event

Subscriber = Callable[[Event], Awaitable[None]]


class MessageBus:
    """Async message bus allowing agents to subscribe to and emit events."""

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[Subscriber]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def publish(self, event: Event) -> None:
        """Dispatch an event to all interested subscribers."""
        async with self._lock:
            listeners = list(self._subscribers.get(event.event_type.value, []))
        await asyncio.gather(*(listener(event) for listener in listeners), return_exceptions=False)

    async def subscribe(self, event_name: str, subscriber: Subscriber) -> None:
        """Register a new subscriber for an event."""
        async with self._lock:
            self._subscribers[event_name].append(subscriber)

    async def unsubscribe(self, event_name: str, subscriber: Subscriber) -> None:
        """Detach a subscriber."""
        async with self._lock:
            if event_name in self._subscribers:
                self._subscribers[event_name] = [
                    existing for existing in self._subscribers[event_name] if existing != subscriber
                ]
                if not self._subscribers[event_name]:
                    del self._subscribers[event_name]
