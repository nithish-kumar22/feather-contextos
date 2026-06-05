"""
Async event stream.

In production this is Kafka / Redis Streams. Here it is an in-process async
fan-out bus with the same semantics: producers publish Events, any number of
consumers (the workflow engine, the live WebSocket feed, agents) subscribe.
"""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Awaitable, Callable

from .models import Event

Handler = Callable[[Event], Awaitable[None]]


class EventStream:
    def __init__(self) -> None:
        self._handlers: list[Handler] = []
        self._subscribers: list[asyncio.Queue[Event]] = []

    def on_event(self, handler: Handler) -> None:
        """Register an in-process consumer invoked synchronously on publish."""
        self._handlers.append(handler)

    async def publish(self, event: Event) -> None:
        for handler in self._handlers:
            await handler(event)
        for q in list(self._subscribers):
            await q.put(event)

    async def subscribe(self) -> AsyncIterator[Event]:
        """Live tail of the stream (used by the WebSocket feed)."""
        q: asyncio.Queue[Event] = asyncio.Queue()
        self._subscribers.append(q)
        try:
            while True:
                yield await q.get()
        finally:
            self._subscribers.remove(q)
