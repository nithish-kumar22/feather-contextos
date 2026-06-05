"""
Orchestrator — wires the whole Operational Memory Layer together.

    Connected systems (CRM/Email/Slack/Tickets)
                  │  events
                  ▼
            Event Stream
                  │
                  ▼
        Workflow State Engine ──▶ Operational Memory Graph (persistent context)
                  │                         ▲
                  ▼                         │
   Reasoning Agents: gap detection ─▶ autonomous recovery ─▶ actions
                  │
                  ▼
   Bottleneck prediction + live broadcast to the UI
"""
from __future__ import annotations

import asyncio
from datetime import datetime

from .agents import BottleneckPredictor, GapDetector, ReasoningAgent, RecoveryAgent
from .demo import build_workflows, timeline
from .event_stream import EventStream
from .memory_graph import MemoryGraph
from .models import Event
from .store import Ledger
from .workflow_engine import WorkflowEngine


class Orchestrator:
    def __init__(self) -> None:
        self.stream = EventStream()
        self._ui_queues: list[asyncio.Queue[dict]] = []
        self._lock = asyncio.Lock()
        self.running = False
        self.virtual_now: datetime | None = None
        self._build()

    def _build(self) -> None:
        self.graph = MemoryGraph()
        self.ledger = Ledger()
        self.engine = WorkflowEngine(self.graph)
        self.detector = GapDetector(self.graph)
        self.recovery = RecoveryAgent(self.graph)
        self.predictor = BottleneckPredictor(self.graph)
        self.reasoner = ReasoningAgent(self.graph)
        for wf in build_workflows():
            self.graph.add_workflow(wf)

    # ----- live UI fan-out ---------------------------------------------- #
    def subscribe_ui(self) -> asyncio.Queue[dict]:
        q: asyncio.Queue[dict] = asyncio.Queue()
        self._ui_queues.append(q)
        return q

    def unsubscribe_ui(self, q: asyncio.Queue[dict]) -> None:
        if q in self._ui_queues:
            self._ui_queues.remove(q)

    async def _broadcast(self) -> None:
        state = self.state()
        for q in list(self._ui_queues):
            await q.put(state)

    # ----- core processing ---------------------------------------------- #
    async def _process(self, event: Event, recover_delay: float = 0.0) -> None:
        """Run one event end-to-end through the pipeline."""
        self.ledger.record_event(event)
        await self.stream.publish(event)         # raw fan-out
        self.engine.apply(event)
        self.virtual_now = event.ts
        self.engine.tick(self.virtual_now)

        new_gaps = self.detector.detect(self.ledger.events, self.virtual_now)
        for gap in new_gaps:
            self.ledger.record_gap(gap)
        if new_gaps:
            # show the gaps light up *before* the agents act, so the
            # detection -> autonomous recovery loop is visible live.
            self.engine.tick(self.virtual_now)
            await self._broadcast()
            if recover_delay:
                await asyncio.sleep(recover_delay)
            for gap in new_gaps:
                for action in self.recovery.recover(gap):
                    self.ledger.record_action(action)

        # recovery may have resolved gaps -> recompute derived risk
        self.engine.tick(self.virtual_now)
        await self._broadcast()

    async def run_scenario(self, step_delay: float = 1.2) -> None:
        async with self._lock:
            if self.running:
                return
            self._build()
            self.running = True
        await self._broadcast()
        try:
            for event in timeline():
                if not self.running:
                    break
                await self._process(event, recover_delay=min(0.8, step_delay * 0.6))
                await asyncio.sleep(step_delay)
        finally:
            self.running = False
            await self._broadcast()

    def reset(self) -> None:
        self.running = False
        self._build()
        self.virtual_now = None

    # ----- ingest a single ad-hoc event (manual injection) --------------- #
    async def ingest(self, event: Event) -> None:
        await self._process(event)

    # ----- state projection --------------------------------------------- #
    def state(self) -> dict:
        snap = self.graph.snapshot()
        gaps = sorted(self.graph.gaps.values(), key=lambda g: g.detected_at)
        return {
            "type": "state",
            "running": self.running,
            "virtual_now": self.virtual_now.isoformat() if self.virtual_now else None,
            "insight": self.reasoner.global_insight(),
            "workflows": [wf.model_dump(mode="json") for wf in self.graph.workflows.values()],
            "graph": snap.model_dump(mode="json"),
            "gaps": [g.model_dump(mode="json") for g in gaps],
            "actions": [a.model_dump(mode="json") for a in self.graph.actions],
            "bottlenecks": [b.model_dump(mode="json") for b in self.predictor.predict()],
            "timeline": [f.model_dump(mode="json") for f in self.ledger.frames],
            "reasoning": {
                wf_id: self.reasoner.narrate(wf_id) for wf_id in self.graph.workflows
            },
            "max_seq": self.ledger.max_seq(),
        }


orchestrator = Orchestrator()
