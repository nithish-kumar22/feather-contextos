"""
Autonomous Workflow Recovery.

For every detected gap the agent decides on and takes a concrete recovery
action: escalate to the right owner, draft a customer update, summarise the
situation, or reassign ownership. This is operational leverage — the system
doesn't just observe the "in between", it closes it.
"""
from __future__ import annotations

from ..memory_graph import MemoryGraph
from ..models import Action, ActionType, Gap, GapType


class RecoveryAgent:
    def __init__(self, graph: MemoryGraph) -> None:
        self.graph = graph

    def recover(self, gap: Gap) -> list[Action]:
        wf = self.graph.workflows.get(gap.workflow_id)
        if wf is None:
            return []
        step = wf.step(gap.step_key) if gap.step_key else None
        owner = (step.owner_team or step.owner) if step else None

        actions: list[Action] = []

        if gap.type in {GapType.STALLED_STEP, GapType.SLA_BREACH}:
            actions.append(
                Action(
                    type=ActionType.ESCALATION,
                    workflow_id=wf.id,
                    customer_id=wf.customer_id,
                    gap_id=gap.id,
                    step_key=gap.step_key,
                    target=owner,
                    title=f"Escalated {step.name if step else 'step'} to {owner}",
                    body=(
                        f"'{step.name if step else 'Step'}' for {wf.customer_name} has "
                        f"breached SLA. Escalating to {owner} with full context and "
                        "requesting completion today."
                    ),
                )
            )

        elif gap.type == GapType.BROKEN_HANDOFF:
            actions.append(
                Action(
                    type=ActionType.NOTIFY_OWNER,
                    workflow_id=wf.id,
                    customer_id=wf.customer_id,
                    gap_id=gap.id,
                    step_key=gap.step_key,
                    target=owner or "onboarding owner",
                    title=f"Notified {owner or 'onboarding owner'} of dropped handoff",
                    body=(
                        f"Upstream work for {wf.customer_name} is complete but "
                        f"'{step.name if step else 'the next step'}' was never started. "
                        "Reassigning and notifying the owner to pick it up now."
                    ),
                )
            )

        elif gap.type == GapType.MISSING_OWNERSHIP:
            assignee = (step.owner_team or step.owner if step else None) or "Operations"
            if step and not step.owner:
                step.owner = assignee
                step.owner_team = step.owner_team or assignee
            actions.append(
                Action(
                    type=ActionType.REASSIGN,
                    workflow_id=wf.id,
                    customer_id=wf.customer_id,
                    gap_id=gap.id,
                    step_key=gap.step_key,
                    target=assignee,
                    title=f"Assigned {step.name if step else 'step'} to {assignee}",
                    body="Unowned but ready step auto-assigned to the responsible team.",
                )
            )

        elif gap.type == GapType.MISSING_FOLLOWUP:
            actions.append(
                Action(
                    type=ActionType.DRAFT_EMAIL,
                    workflow_id=wf.id,
                    customer_id=wf.customer_id,
                    gap_id=gap.id,
                    title=f"Drafted customer update for {wf.customer_name}",
                    target="Account owner",
                    body=self._draft_email(wf.customer_name),
                )
            )

        elif gap.type == GapType.SENTIMENT_RISK:
            actions.append(
                Action(
                    type=ActionType.SUMMARY,
                    workflow_id=wf.id,
                    customer_id=wf.customer_id,
                    gap_id=gap.id,
                    target="Account owner",
                    title=f"Risk summary generated for {wf.customer_name}",
                    body=(
                        f"{wf.customer_name} sentiment is {wf.sentiment:+.2f} with "
                        f"{len(self.graph.open_gaps(wf.id))} open operational gap(s). "
                        "Recommend account owner reach out proactively today."
                    ),
                )
            )

        for a in actions:
            self.graph.add_action(a)
            self.graph.remember(wf.id, f"ACTION: {a.title}")

        # autonomous recovery closes the gap once the action is taken
        if actions:
            gap.resolved = True
            from datetime import datetime, timezone

            gap.resolved_at = datetime.now(timezone.utc)
            self.graph.remember(wf.id, f"Gap resolved by autonomous recovery: {gap.title}")

        return actions

    @staticmethod
    def _draft_email(customer_name: str) -> str:
        return (
            f"Hi {customer_name} team,\n\n"
            "Thanks for flagging the onboarding timeline concern. I want to close the "
            "loop directly: your support escalation has been picked up, and I'm "
            "personally tracking the remaining onboarding steps to completion. I'll "
            "share a concrete timeline by end of day.\n\n"
            "Apologies for the delay in following up — you should not have had to wait.\n\n"
            "Best,\nYour account team"
        )
