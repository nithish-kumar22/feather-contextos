"""
Operational Gap Detection — the magic.

The failures in enterprise operations happen *between* systems, people and
ownership transitions. This agent reconstructs operational state across systems
and surfaces the discontinuities that no single tool can see:

  - stalled steps / SLA breaches
  - broken or forgotten handoffs (a step is unblocked but nobody picked it up)
  - missing follow-ups after a support escalation
  - missing ownership
  - sentiment-driven account risk

It is idempotent: an open gap with the same (workflow, type, step) signature is
never created twice.
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..memory_graph import MemoryGraph
from ..models import (
    Event,
    EventType,
    Gap,
    GapType,
    Severity,
    StepStatus,
    WorkflowStatus,
)

HANDOFF_GRACE_MIN = 30      # sim-minutes a ready step may sit before it's a gap
FOLLOWUP_GRACE_MIN = 45     # sim-minutes after escalation before follow-up is "missing"
SENTIMENT_RISK_THRESHOLD = -0.3


def _now() -> datetime:
    return datetime.now(timezone.utc)


class GapDetector:
    def __init__(self, graph: MemoryGraph) -> None:
        self.graph = graph

    def _exists(self, workflow_id: str, gtype: GapType, step_key: str | None) -> bool:
        """A gap with this signature was already raised (open OR already
        recovered). We never re-raise the same operational discontinuity — once
        recovery has acted on it, re-detecting it would be noise."""
        return any(
            g.workflow_id == workflow_id and g.type == gtype and g.step_key == step_key
            for g in self.graph.gaps.values()
        )

    def detect(self, events: list[Event], now: datetime | None = None) -> list[Gap]:
        now = now or _now()
        new: list[Gap] = []

        for wf in self.graph.workflows.values():
            done = {s.key for s in wf.steps if s.status == StepStatus.DONE}

            for step in wf.steps:
                # 1) stalled step (SLA breach)
                if step.status == StepStatus.STALLED and not self._exists(
                    wf.id, GapType.STALLED_STEP, step.key
                ):
                    elapsed = (
                        int((now - step.started_at).total_seconds() / 60)
                        if step.started_at
                        else 0
                    )
                    new.append(
                        Gap(
                            type=GapType.STALLED_STEP,
                            severity=Severity.HIGH,
                            workflow_id=wf.id,
                            customer_id=wf.customer_id,
                            step_key=step.key,
                            title=f"{step.name} stalled",
                            detail=(
                                f"No completion from {step.owner_team or step.owner} after "
                                f"{elapsed}m (SLA {step.sla_minutes}m). Customer risk increasing."
                            ),
                            evidence=[
                                f"'{step.name}' in progress since "
                                f"{step.started_at.strftime('%H:%M') if step.started_at else '—'}",
                                f"SLA budget {step.sla_minutes}m exceeded",
                            ],
                        )
                    )

                # 2) missing ownership
                if (
                    step.status in {StepStatus.IN_PROGRESS, StepStatus.PENDING}
                    and not step.owner
                    and set(step.depends_on) <= done
                    and not self._exists(wf.id, GapType.MISSING_OWNERSHIP, step.key)
                ):
                    new.append(
                        Gap(
                            type=GapType.MISSING_OWNERSHIP,
                            severity=Severity.MEDIUM,
                            workflow_id=wf.id,
                            customer_id=wf.customer_id,
                            step_key=step.key,
                            title=f"{step.name} has no owner",
                            detail="Step is ready to proceed but nobody is assigned.",
                            evidence=["Dependencies satisfied", "Owner unset"],
                        )
                    )

                # 3) broken / forgotten handoff: step is ready (deps done) but
                #    still pending well past the grace window.
                if (
                    step.status == StepStatus.PENDING
                    and step.depends_on
                    and set(step.depends_on) <= done
                    and step.last_activity_at
                    and (now - step.last_activity_at).total_seconds() / 60 > HANDOFF_GRACE_MIN
                    and not self._exists(wf.id, GapType.BROKEN_HANDOFF, step.key)
                ):
                    deps = ", ".join(step.depends_on)
                    new.append(
                        Gap(
                            type=GapType.BROKEN_HANDOFF,
                            severity=Severity.HIGH,
                            workflow_id=wf.id,
                            customer_id=wf.customer_id,
                            step_key=step.key,
                            title=f"Broken handoff into {step.name}",
                            detail=(
                                f"'{deps}' completed but '{step.name}' was never picked up. "
                                "Workflow stalled silently between owners."
                            ),
                            evidence=[
                                f"Upstream done: {deps}",
                                f"'{step.name}' untouched for "
                                f">{HANDOFF_GRACE_MIN}m",
                            ],
                        )
                    )

            # 4) missing follow-up after a support escalation
            self._detect_missing_followup(wf.id, events, now, new)

            # 5) sentiment-driven account risk
            if (
                wf.sentiment <= SENTIMENT_RISK_THRESHOLD
                and wf.status != WorkflowStatus.COMPLETED
                and not self._exists(wf.id, GapType.SENTIMENT_RISK, None)
            ):
                new.append(
                    Gap(
                        type=GapType.SENTIMENT_RISK,
                        severity=Severity.HIGH if wf.sentiment <= -0.5 else Severity.MEDIUM,
                        workflow_id=wf.id,
                        customer_id=wf.customer_id,
                        title="Customer sentiment deteriorating",
                        detail=(
                            f"Rolling sentiment {wf.sentiment:+.2f}. Escalation risk on an "
                            "account with active operational gaps."
                        ),
                        evidence=[n for s in wf.steps for n in s.notes][-3:]
                        or ["Negative signals detected across systems"],
                    )
                )

        for g in new:
            self.graph.add_gap(g)
            self.graph.remember(g.workflow_id, f"GAP detected: {g.title} — {g.detail}")
        return new

    def _detect_missing_followup(
        self, wf_id: str, events: list[Event], now: datetime, sink: list[Gap]
    ) -> None:
        escalations = [
            e for e in events if e.workflow_id == wf_id and e.type == EventType.TICKET_ESCALATED
        ]
        if not escalations:
            return
        last_esc = max(escalations, key=lambda e: e.ts)
        followups = [
            e
            for e in events
            if e.workflow_id == wf_id
            and e.type == EventType.EMAIL_SENT
            and e.ts > last_esc.ts
        ]
        overdue = (now - last_esc.ts).total_seconds() / 60 > FOLLOWUP_GRACE_MIN
        if not followups and overdue and not self._exists(
            wf_id, GapType.MISSING_FOLLOWUP, None
        ):
            wf = self.graph.workflows[wf_id]
            sink.append(
                Gap(
                    type=GapType.MISSING_FOLLOWUP,
                    severity=Severity.HIGH,
                    workflow_id=wf_id,
                    customer_id=wf.customer_id,
                    title="Follow-up not completed after escalation",
                    detail=(
                        "Support escalation raised but no customer follow-up email was sent. "
                        "Handoff between support and account ownership dropped."
                    ),
                    evidence=[
                        f"Escalation at {last_esc.ts.strftime('%H:%M')}: {last_esc.summary}",
                        "No outbound email since escalation",
                    ],
                )
            )
