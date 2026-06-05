"use client";

import { useMemo } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  Edge,
  Node,
  ReactFlow,
} from "@xyflow/react";
import { OmlNode } from "./GraphNode";
import type { OmlState } from "@/lib/api";

const nodeTypes = { oml: OmlNode };

const LANE = 380;
const ROW_DY = 150;
const STEP_DX = 215;

export function GraphView({ state }: { state: OmlState }) {
  const { nodes, edges } = useMemo(() => buildGraph(state), [state]);

  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      nodeTypes={nodeTypes}
      fitView
      fitViewOptions={{ padding: 0.15 }}
      minZoom={0.2}
      maxZoom={1.6}
      proOptions={{ hideAttribution: true }}
      nodesDraggable
      nodesConnectable={false}
      elementsSelectable
    >
      <Background variant={BackgroundVariant.Dots} gap={22} size={1} color="#1c2436" />
      <Controls showInteractive={false} className="!bg-panel !border-edge" />
    </ReactFlow>
  );
}

function buildGraph(state: OmlState): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = [];
  const edges: Edge[] = [];
  const seen = new Set<string>();

  const add = (n: Node) => {
    if (seen.has(n.id)) return;
    seen.add(n.id);
    nodes.push(n);
  };

  const openGaps = state.gaps.filter((g) => !g.resolved);
  const recentActions = state.actions.slice(-12);

  state.workflows.forEach((wf, L) => {
    const rowY = L * LANE + ROW_DY;
    const stepIndex = new Map<string, number>();
    wf.steps.forEach((s, i) => stepIndex.set(s.key, i));
    const stepX = (key: string) => 460 + (stepIndex.get(key) ?? 0) * STEP_DX;

    const custId = `cust:${wf.customer_id}`;
    add({
      id: custId,
      type: "oml",
      position: { x: 0, y: rowY },
      data: {
        kind: "customer",
        label: wf.customer_name,
        status: wf.status,
        sub: `sentiment ${wf.sentiment >= 0 ? "+" : ""}${wf.sentiment.toFixed(2)}`,
      },
    });

    add({
      id: wf.id,
      type: "oml",
      position: { x: 215, y: rowY },
      data: { kind: "workflow", label: "Onboarding", status: wf.status, sub: `risk ${wf.risk_score.toFixed(0)}` },
    });
    edges.push(edge(custId, wf.id, "has"));

    wf.steps.forEach((s, i) => {
      const sid = `${wf.id}:${s.key}`;
      add({
        id: sid,
        type: "oml",
        position: { x: stepX(s.key), y: rowY },
        data: {
          kind: "step",
          label: s.name,
          status: s.status,
          sub: s.owner_team ? `${s.owner_team}` : "unassigned",
        },
      });
      if (s.depends_on.length === 0) {
        edges.push(edge(wf.id, sid, "contains"));
      }
      s.depends_on.forEach((dep) => edges.push(edge(`${wf.id}:${dep}`, sid, "depends")));

      if (s.owner) {
        const oid = `${sid}:owner`;
        add({
          id: oid,
          type: "oml",
          position: { x: stepX(s.key), y: rowY + 120 },
          data: { kind: "owner", label: s.owner, status: null, sub: s.owner_team ?? "" },
        });
        edges.push(edge(sid, oid, "owns"));
      }
    });

    // open gaps overlay (above the relevant step / workflow)
    const gapCount = new Map<string, number>();
    openGaps
      .filter((g) => g.workflow_id === wf.id)
      .forEach((g) => {
        const anchorX = g.step_key ? stepX(g.step_key) : 215;
        const k = gapCount.get(anchorX.toString()) ?? 0;
        gapCount.set(anchorX.toString(), k + 1);
        add({
          id: g.id,
          type: "oml",
          position: { x: anchorX, y: rowY - 110 - k * 78 },
          data: { kind: "gap", label: g.title, status: g.severity },
        });
        const tgt = g.step_key ? `${wf.id}:${g.step_key}` : wf.id;
        edges.push(edge(g.id, tgt, "blocks"));
      });

    // recent actions overlay (below)
    const actCount = new Map<string, number>();
    recentActions
      .filter((a) => a.workflow_id === wf.id)
      .forEach((a) => {
        const anchorX = a.step_key ? stepX(a.step_key) : 215;
        const k = actCount.get(anchorX.toString()) ?? 0;
        actCount.set(anchorX.toString(), k + 1);
        add({
          id: a.id,
          type: "oml",
          position: { x: anchorX, y: rowY + 250 + k * 70 },
          data: { kind: "action", label: a.title, status: null, sub: a.target ?? "" },
        });
        const tgt = a.step_key ? `${wf.id}:${a.step_key}` : wf.id;
        if (seen.has(tgt)) edges.push(edge(a.id, tgt, "affects"));
      });
  });

  return { nodes, edges };
}

function edge(source: string, target: string, kind: string): Edge {
  const styles: Record<string, Partial<Edge>> = {
    has: { style: { stroke: "#33415c" } },
    contains: { style: { stroke: "#2f3b54" } },
    depends: { style: { stroke: "#3b4a6b", strokeWidth: 1.5 } },
    owns: { style: { stroke: "#2a3650", strokeDasharray: "2 3" } },
    blocks: { style: { stroke: "#f43f5e", strokeWidth: 1.5, strokeDasharray: "4 3" }, animated: true },
    affects: { style: { stroke: "#34d399", strokeWidth: 1.2, strokeDasharray: "3 3" } },
  };
  return {
    id: `${source}->${target}:${kind}`,
    source,
    target,
    type: "default",
    ...(styles[kind] ?? {}),
  };
}
