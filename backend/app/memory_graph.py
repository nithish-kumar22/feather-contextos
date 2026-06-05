"""
Operational Memory Graph.

A live graph of customers, workflows, steps, owners, systems, gaps and the
autonomous actions taken to recover them. In production this is Neo4j; here we
use networkx with the same node/edge model and project a JSON snapshot for the
frontend's React Flow canvas.

The graph is also the *persistent context engine*: every workflow carries an
evolving reasoning chain so the system maintains operational understanding over
time instead of being session-based / stateless.
"""
from __future__ import annotations

from datetime import datetime, timezone

import networkx as nx

from .models import (
    Action,
    Gap,
    GraphEdge,
    GraphNode,
    GraphSnapshot,
    Step,
    StepStatus,
    SystemType,
    Workflow,
    WorkflowStatus,
)

SYSTEMS = [SystemType.CRM, SystemType.EMAIL, SystemType.SLACK, SystemType.TICKETS]


class MemoryGraph:
    def __init__(self) -> None:
        self.workflows: dict[str, Workflow] = {}
        self.gaps: dict[str, Gap] = {}
        self.actions: list[Action] = []
        # persistent reasoning chain per workflow (operational memory)
        self.context: dict[str, list[str]] = {}

    # ----- registration -------------------------------------------------- #
    def add_workflow(self, wf: Workflow) -> None:
        self.workflows[wf.id] = wf
        self.context.setdefault(wf.id, [])
        self.remember(wf.id, f"Workflow '{wf.name}' opened for {wf.customer_name}.")

    def add_gap(self, gap: Gap) -> None:
        self.gaps[gap.id] = gap

    def add_action(self, action: Action) -> None:
        self.actions.append(action)

    def remember(self, workflow_id: str, note: str) -> None:
        """Append to the persistent operational reasoning chain."""
        chain = self.context.setdefault(workflow_id, [])
        ts = datetime.now(timezone.utc).strftime("%H:%M")
        chain.append(f"{ts} · {note}")

    def open_gaps(self, workflow_id: str | None = None) -> list[Gap]:
        gaps = [g for g in self.gaps.values() if not g.resolved]
        if workflow_id:
            gaps = [g for g in gaps if g.workflow_id == workflow_id]
        return gaps

    # ----- projection to React Flow ------------------------------------- #
    def snapshot(self) -> GraphSnapshot:
        g = nx.DiGraph()
        nodes: dict[str, GraphNode] = {}
        edges: list[GraphEdge] = []

        def node(nid: str, kind: str, label: str, status: str | None = None, **meta):
            if nid not in nodes:
                nodes[nid] = GraphNode(id=nid, kind=kind, label=label, status=status, meta=meta)
                g.add_node(nid)

        def edge(src: str, dst: str, kind: str):
            if src in nodes and dst in nodes:
                edges.append(GraphEdge(source=src, target=dst, kind=kind))
                g.add_edge(src, dst)

        # systems (shared infrastructure nodes)
        for s in SYSTEMS:
            node(f"sys:{s.value}", "system", s.value.upper())

        owners_seen: set[str] = set()

        for wf in self.workflows.values():
            node(
                f"cust:{wf.customer_id}",
                "customer",
                wf.customer_name,
                status=wf.status.value,
                sentiment=round(wf.sentiment, 2),
            )
            node(
                wf.id,
                "workflow",
                wf.name,
                status=wf.status.value,
                risk=round(wf.risk_score, 1),
            )
            edge(f"cust:{wf.customer_id}", wf.id, "has")

            prev_key: str | None = None
            for step in wf.steps:
                sid = f"{wf.id}:{step.key}"
                node(
                    sid,
                    "step",
                    step.name,
                    status=step.status.value,
                    owner=step.owner,
                    team=step.owner_team,
                )
                edge(wf.id, sid, "contains")
                # dependency chain between steps
                for dep in step.depends_on:
                    edge(f"{wf.id}:{dep}", sid, "depends_on")
                if prev_key and not step.depends_on:
                    edge(f"{wf.id}:{prev_key}", sid, "depends_on")
                prev_key = step.key

                # owner nodes
                if step.owner:
                    oid = f"owner:{step.owner}"
                    if oid not in owners_seen:
                        node(oid, "owner", step.owner, team=step.owner_team)
                        owners_seen.add(oid)
                    edge(sid, oid, "owns")

        # gaps + actions overlay the graph (the operational "in between")
        for gap in self.open_gaps():
            gid = gap.id
            node(gid, "gap", gap.title, status=gap.severity.value, type=gap.type.value)
            if gap.step_key:
                edge(gid, f"{gap.workflow_id}:{gap.step_key}", "blocks")
            else:
                edge(gid, gap.workflow_id, "blocks")

        for action in self.actions[-12:]:
            aid = action.id
            node(aid, "action", action.title, status="taken", type=action.type.value)
            if action.gap_id and action.gap_id in nodes:
                edge(aid, action.gap_id, "resolves")
            elif action.step_key:
                edge(aid, f"{action.workflow_id}:{action.step_key}", "affects")
            else:
                edge(aid, action.workflow_id, "affects")

        return GraphSnapshot(nodes=list(nodes.values()), edges=edges)
