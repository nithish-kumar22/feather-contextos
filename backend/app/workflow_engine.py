"""
Workflow State Engine.

A durable, long-running state machine over enterprise workflows — the role
Temporal plays in production. It consumes events from the stream and:

  - advances steps through their lifecycle (pending -> in_progress -> done)
  - records cross-system activity against the right step
  - tracks rolling customer sentiment from Slack / email signals
  - marks steps stalled when their SLA budget is exceeded
  - keeps a rolling risk score per workflow

It does NOT decide what to do about problems — that is the agents' job. The
engine's only responsibility is maintaining an accurate, continuous picture of
operational state across systems and over time.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .memory_graph import MemoryGraph
from .models import (
    Event,
    EventType,
    Step,
    StepStatus,
    Workflow,
    WorkflowStatus,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# events that signal real human/system activity against a step
ACTIVITY_EVENTS = {
    EventType.STAGE_CHANGED,
    EventType.EMAIL_SENT,
    EventType.EMAIL_RECEIVED,
    EventType.SLACK_MESSAGE,
    EventType.TICKET_CREATED,
    EventType.TICKET_UPDATED,
    EventType.TICKET_ESCALATED,
    EventType.CONTRACT_SIGNED,
}


class WorkflowEngine:
    def __init__(self, graph: MemoryGraph) -> None:
        self.graph = graph

    # ----- event ingestion ---------------------------------------------- #
    def apply(self, event: Event) -> None:
        if not event.workflow_id:
            return
        wf = self.graph.workflows.get(event.workflow_id)
        if wf is None:
            return

        # rolling sentiment from any signal that carries it
        if event.sentiment:
            wf.sentiment = round(0.6 * wf.sentiment + 0.4 * event.sentiment, 3)
            if event.sentiment < -0.2:
                self.graph.remember(
                    wf.id, f"Negative signal: \"{event.summary}\" (sentiment {event.sentiment:+.1f})."
                )

        step = wf.step(event.step_key) if event.step_key else None
        if step and event.type in ACTIVITY_EVENTS:
            step.last_activity_at = event.ts

        # explicit step transitions carried in payload
        action = event.payload.get("action")
        if step and action:
            self._transition(wf, step, action, event)

        # contextual signals attach to the step's notes (persistent context)
        if step and event.type in {EventType.SLACK_MESSAGE, EventType.TICKET_ESCALATED}:
            step.notes.append(event.summary)
            self.graph.remember(wf.id, f"Signal on '{step.name}': {event.summary}")

        self._recompute(wf)

    def _transition(self, wf: Workflow, step: Step, action: str, event: Event) -> None:
        if action == "start" and step.status in {StepStatus.PENDING, StepStatus.BLOCKED}:
            step.status = StepStatus.IN_PROGRESS
            step.started_at = event.ts
            step.last_activity_at = event.ts
            self.graph.remember(wf.id, f"'{step.name}' started (owner: {step.owner}).")
        elif action == "complete":
            step.status = StepStatus.DONE
            step.completed_at = event.ts
            self.graph.remember(wf.id, f"'{step.name}' completed.")
            self._mark_eligible(wf, at=event.ts)
        elif action == "block":
            step.status = StepStatus.BLOCKED
            self.graph.remember(wf.id, f"'{step.name}' blocked: {event.summary}")

    def _mark_eligible(self, wf: Workflow, at: datetime) -> None:
        """A pending step whose dependencies are all done is now *eligible*. We
        deliberately leave it PENDING (not auto-started) and stamp the moment it
        became ready, so the gap-detector can catch a broken/forgotten handoff
        if no owner picks it up."""
        done = {s.key for s in wf.steps if s.status == StepStatus.DONE}
        for s in wf.steps:
            if s.status == StepStatus.PENDING and s.depends_on and set(s.depends_on) <= done:
                if s.last_activity_at is None:
                    s.last_activity_at = at
                    self.graph.remember(
                        wf.id, f"'{s.name}' is now ready (handoff window opened)."
                    )

    # ----- periodic SLA / stall maintenance ----------------------------- #
    def tick(self, now: datetime | None = None) -> None:
        now = now or _now()
        for wf in self.graph.workflows.values():
            for step in wf.steps:
                if step.status == StepStatus.IN_PROGRESS and step.started_at:
                    elapsed = (now - step.started_at).total_seconds() / 60.0
                    if elapsed > step.sla_minutes:
                        if step.status != StepStatus.STALLED:
                            self.graph.remember(
                                wf.id,
                                f"'{step.name}' exceeded SLA "
                                f"({int(elapsed)}m > {step.sla_minutes}m) → stalled.",
                            )
                        step.status = StepStatus.STALLED
            self._recompute(wf)

    # ----- derived state ------------------------------------------------- #
    def _recompute(self, wf: Workflow) -> None:
        wf.updated_at = _now()
        risk = 0.0
        for step in wf.steps:
            if step.status == StepStatus.STALLED:
                risk += 35
            elif step.status == StepStatus.BLOCKED:
                risk += 25
            elif step.status == StepStatus.AT_RISK:
                risk += 15
        # negative sentiment amplifies risk
        if wf.sentiment < 0:
            risk += min(30.0, abs(wf.sentiment) * 40)
        # open gaps add risk
        risk += 10 * len(self.graph.open_gaps(wf.id))
        wf.risk_score = float(min(100.0, risk))

        if all(s.status == StepStatus.DONE for s in wf.steps):
            wf.status = WorkflowStatus.COMPLETED
        elif any(s.status == StepStatus.STALLED for s in wf.steps):
            wf.status = WorkflowStatus.STALLED
        elif wf.risk_score >= 40:
            wf.status = WorkflowStatus.AT_RISK
        else:
            wf.status = WorkflowStatus.ACTIVE
