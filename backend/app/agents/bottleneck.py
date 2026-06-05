"""
Bottleneck Prediction.

Aggregates operational state across every active workflow to forecast where
work will break next: overloaded teams, chronically slow step types, and
high-risk accounts. Enterprise-grade foresight rather than after-the-fact
reporting.
"""
from __future__ import annotations

from collections import defaultdict

from ..memory_graph import MemoryGraph
from ..models import Bottleneck, GapType, StepStatus, WorkflowStatus


class BottleneckPredictor:
    def __init__(self, graph: MemoryGraph) -> None:
        self.graph = graph

    def predict(self) -> list[Bottleneck]:
        team_load: dict[str, list[str]] = defaultdict(list)   # team -> workflow ids w/ trouble
        step_load: dict[str, list[str]] = defaultdict(list)   # step type -> workflow ids
        account_risk: list[Bottleneck] = []

        for wf in self.graph.workflows.values():
            for step in wf.steps:
                if step.status in {StepStatus.STALLED, StepStatus.BLOCKED, StepStatus.AT_RISK}:
                    team = step.owner_team or step.owner or "Unassigned"
                    team_load[team].append(wf.id)
                    step_load[step.name].append(wf.id)

            if wf.risk_score >= 50 and wf.status != WorkflowStatus.COMPLETED:
                account_risk.append(
                    Bottleneck(
                        scope=f"account:{wf.customer_id}",
                        label=wf.customer_name,
                        risk=round(wf.risk_score, 1),
                        reason=(
                            f"Risk {wf.risk_score:.0f}/100 · sentiment {wf.sentiment:+.2f} · "
                            f"{len(self.graph.open_gaps(wf.id))} open gap(s)"
                        ),
                        impacted_workflows=[wf.id],
                    )
                )

        out: list[Bottleneck] = []
        for team, wfs in team_load.items():
            count = len(set(wfs))
            risk = min(100.0, 30 + 25 * count)
            out.append(
                Bottleneck(
                    scope=f"team:{team}",
                    label=team,
                    risk=round(risk, 1),
                    reason=f"{count} workflow(s) currently blocked or stalled on this team.",
                    impacted_workflows=sorted(set(wfs)),
                )
            )
        for step_name, wfs in step_load.items():
            count = len(set(wfs))
            if count >= 1:
                out.append(
                    Bottleneck(
                        scope=f"step:{step_name}",
                        label=step_name,
                        risk=round(min(100.0, 20 + 30 * count), 1),
                        reason=f"'{step_name}' is a recurring stall point ({count} active).",
                        impacted_workflows=sorted(set(wfs)),
                    )
                )

        out.extend(account_risk)
        out.sort(key=lambda b: b.risk, reverse=True)
        return out[:8]
