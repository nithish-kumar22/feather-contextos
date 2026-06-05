"""
Operational ledger — the persistent, append-only record of everything that
happens. This is what powers "Operational Memory Replay" (git history for
enterprise operations): every event, gap and action is timestamped and kept
forever so any past operational state can be reconstructed.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from .models import Action, Event, Gap

FrameKind = Literal["event", "gap", "action"]


class TimelineFrame(BaseModel):
    """A single immutable entry on the operational timeline."""

    seq: int
    kind: FrameKind
    ts: datetime
    title: str
    detail: str = ""
    customer_id: str | None = None
    workflow_id: str | None = None
    ref_id: str | None = None
    severity: str | None = None


class Ledger:
    def __init__(self) -> None:
        self.events: list[Event] = []
        self.gaps: list[Gap] = []
        self.actions: list[Action] = []
        self.frames: list[TimelineFrame] = []
        self._seq = 0

    def _next(self) -> int:
        self._seq += 1
        return self._seq

    def record_event(self, e: Event) -> None:
        self.events.append(e)
        self.frames.append(
            TimelineFrame(
                seq=self._next(),
                kind="event",
                ts=e.ts,
                title=e.summary or e.type.value,
                detail=f"{e.system.value} · {e.type.value}",
                customer_id=e.customer_id,
                workflow_id=e.workflow_id,
                ref_id=e.id,
            )
        )

    def record_gap(self, g: Gap) -> None:
        self.gaps.append(g)
        self.frames.append(
            TimelineFrame(
                seq=self._next(),
                kind="gap",
                ts=g.detected_at,
                title=g.title,
                detail=g.detail,
                customer_id=g.customer_id,
                workflow_id=g.workflow_id,
                ref_id=g.id,
                severity=g.severity.value,
            )
        )

    def record_action(self, a: Action) -> None:
        self.actions.append(a)
        self.frames.append(
            TimelineFrame(
                seq=self._next(),
                kind="action",
                ts=a.ts,
                title=a.title,
                detail=a.body,
                customer_id=a.customer_id,
                workflow_id=a.workflow_id,
                ref_id=a.id,
            )
        )

    # ----- replay -------------------------------------------------------- #
    def frames_until(self, seq: int) -> list[TimelineFrame]:
        return [f for f in self.frames if f.seq <= seq]

    def max_seq(self) -> int:
        return self._seq
