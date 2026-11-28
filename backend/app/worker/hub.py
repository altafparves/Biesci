import asyncio
from collections import deque
from datetime import datetime, timezone
from typing import Any

PRD_HUB_EVENTS = (
    "SourceStatusChanged",
    "QuestionsExtracted",
    "TagsNeedReview",
    "InsightsUpdated",
    "ExportReady",
)


class ProcessingHub:
    """In-memory pub/sub hub broadcasting the 5 PRD Page 11 processing events to WebSocket & SSE clients."""

    def __init__(self, max_history: int = 100) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = {}
        self._history: dict[str, deque[dict[str, Any]]] = {}
        self._max_history = max_history

    def subscribe(self, workspace_id: str) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._subscribers.setdefault(workspace_id, set()).add(queue)
        return queue

    def unsubscribe(self, workspace_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        subs = self._subscribers.get(workspace_id)
        if subs and queue in subs:
            subs.remove(queue)

    async def publish(
        self,
        event: str,
        workspace_id: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        envelope: dict[str, Any] = {
            "event": event,
            "workspaceId": workspace_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **payload,
        }
        hist = self._history.setdefault(workspace_id, deque(maxlen=self._max_history))
        hist.append(envelope)

        # Deliver to workspace-specific subscribers and wildcard ("*") subscribers
        for key in (workspace_id, "*"):
            for queue in list(self._subscribers.get(key, ())):
                await queue.put(envelope)
        return envelope

    def get_recent_events(self, workspace_id: str) -> list[dict[str, Any]]:
        return list(self._history.get(workspace_id, ()))

    def clear_history(self) -> None:
        self._history.clear()


processing_hub = ProcessingHub()
