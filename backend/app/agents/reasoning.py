"""
Persistent Context Engine / Reasoning Agent.

Most AI systems are session-based and lose context. This agent maintains an
evolving operational understanding of each workflow over time — current state,
open decisions, blockers, the historical reasoning chain, and the most likely
next action — by reading the persistent memory the engine accumulates.

The narrative is generated deterministically from operational state so the demo
is reproducible offline. The same interface (`narrate`) is where a hosted LLM
(OpenAI / Claude) would slot in for richer language.
"""
from __future__ import annotations

from ..memory_graph import MemoryGraph
from ..models import GapType, StepStatus, WorkflowStatus


class ReasoningAgent:
    def __init__(self, graph: MemoryGraph) -> None:
        self.graph = graph

    def narrate(self, workflow_id: str) -> dict:
        wf = self.graph.workflows.get(workflow_id)
        if wf is None:
            return {}

        done = [s for s in wf.steps if s.status == StepStatus.DONE]
        active = [s for s in wf.steps if s.status == StepStatus.IN_PROGRESS]
        stuck = [
            s for s in wf.steps if s.status in {StepStatus.STALLED, StepStatus.BLOCKED}
        ]
        pending = [s for s in wf.steps if s.status == StepStatus.PENDING]
        gaps = self.graph.open_gaps(workflow_id)

        blockers = [f"{s.name} ({s.status.value}, owner {s.owner_team or s.owner})" for s in stuck]
        next_step = self._next_action(wf, stuck, pending, gaps)

        return {
            "workflow_id": wf.id,
            "customer": wf.customer_name,
            "status": wf.status.value,
            "risk_score": round(wf.risk_score, 1),
            "sentiment": round(wf.sentiment, 2),
            "progress": f"{len(done)}/{len(wf.steps)} steps complete",
            "current_state": self._state_sentence(wf, active, stuck),
            "blockers": blockers,
            "open_decisions": [g.title for g in gaps],
            "likely_next_action": next_step,
            "reasoning_chain": self.graph.context.get(workflow_id, [])[-12:],
        }

    def _state_sentence(self, wf, active, stuck) -> str:
        if wf.status == WorkflowStatus.COMPLETED:
            return "Workflow completed; all handoffs closed."
        parts = []
        if active:
            parts.append("active on " + ", ".join(s.name for s in active))
        if stuck:
            parts.append("stalled on " + ", ".join(s.name for s in stuck))
        if not parts:
            parts.append("waiting on next owner")
        return f"{wf.customer_name} workflow is " + "; ".join(parts) + "."

    def _next_action(self, wf, stuck, pending, gaps) -> str:
        if gaps:
            g = max(gaps, key=lambda x: x.severity.value)
            if g.type == GapType.MISSING_FOLLOWUP:
                return "Send the drafted customer follow-up and confirm onboarding timeline."
            if g.type == GapType.BROKEN_HANDOFF and g.step_key:
                s = wf.step(g.step_key)
                return f"Notify {s.owner_team or s.owner} to start '{s.name}' immediately."
            if g.type == GapType.STALLED_STEP and g.step_key:
                s = wf.step(g.step_key)
                return f"Escalate '{s.name}' to {s.owner_team or s.owner}."
            if g.type == GapType.SENTIMENT_RISK:
                return "Account owner should reach out proactively before churn risk grows."
        if stuck:
            s = stuck[0]
            return f"Unblock '{s.name}' ({s.owner_team or s.owner})."
        if pending:
            return f"Begin '{pending[0].name}'."
        return "Monitor; no action required."

    def global_insight(self) -> str:
        wfs = list(self.graph.workflows.values())
        if not wfs:
            return "No active workflows."
        at_risk = [w for w in wfs if w.status in {WorkflowStatus.AT_RISK, WorkflowStatus.STALLED}]
        gaps = self.graph.open_gaps()
        return (
            f"Tracking {len(wfs)} workflow(s); {len(at_risk)} at risk, "
            f"{len(gaps)} open operational gap(s), "
            f"{len(self.graph.actions)} autonomous action(s) taken."
        )
