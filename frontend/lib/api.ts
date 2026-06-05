"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export const API = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";
export const WS = API.replace(/^http/, "ws") + "/ws";

// ---- types (mirror backend models) ---------------------------------------
export interface Step {
  key: string;
  name: string;
  owner: string | null;
  owner_team: string | null;
  status: string;
  depends_on: string[];
  sla_minutes: number;
  notes: string[];
}
export interface Workflow {
  id: string;
  name: string;
  customer_id: string;
  customer_name: string;
  status: string;
  steps: Step[];
  risk_score: number;
  sentiment: number;
}
export interface Gap {
  id: string;
  type: string;
  severity: string;
  workflow_id: string;
  customer_id: string;
  step_key: string | null;
  title: string;
  detail: string;
  detected_at: string;
  resolved: boolean;
  evidence: string[];
}
export interface ActionItem {
  id: string;
  type: string;
  workflow_id: string;
  customer_id: string;
  gap_id: string | null;
  step_key: string | null;
  title: string;
  body: string;
  target: string | null;
  ts: string;
}
export interface GraphNode {
  id: string;
  kind: string;
  label: string;
  status: string | null;
  meta: Record<string, unknown>;
}
export interface GraphEdge {
  source: string;
  target: string;
  kind: string;
}
export interface Bottleneck {
  scope: string;
  label: string;
  risk: number;
  reason: string;
  impacted_workflows: string[];
}
export interface TimelineFrame {
  seq: number;
  kind: "event" | "gap" | "action";
  ts: string;
  title: string;
  detail: string;
  customer_id: string | null;
  workflow_id: string | null;
  ref_id: string | null;
  severity: string | null;
}
export interface Reasoning {
  workflow_id: string;
  customer: string;
  status: string;
  risk_score: number;
  sentiment: number;
  progress: string;
  current_state: string;
  blockers: string[];
  open_decisions: string[];
  likely_next_action: string;
  reasoning_chain: string[];
}
export interface OmlState {
  type: string;
  running: boolean;
  virtual_now: string | null;
  insight: string;
  workflows: Workflow[];
  graph: { nodes: GraphNode[]; edges: GraphEdge[] };
  gaps: Gap[];
  actions: ActionItem[];
  bottlenecks: Bottleneck[];
  timeline: TimelineFrame[];
  reasoning: Record<string, Reasoning>;
  max_seq: number;
}

// ---- live state hook ------------------------------------------------------
export function useOml() {
  const [state, setState] = useState<OmlState | null>(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let stop = false;
    let retry: ReturnType<typeof setTimeout>;

    const connect = () => {
      if (stop) return;
      const sock = new WebSocket(WS);
      wsRef.current = sock;
      sock.onopen = () => setConnected(true);
      sock.onmessage = (e) => setState(JSON.parse(e.data));
      sock.onclose = () => {
        setConnected(false);
        if (!stop) retry = setTimeout(connect, 1500);
      };
      sock.onerror = () => sock.close();
    };
    connect();
    return () => {
      stop = true;
      clearTimeout(retry);
      wsRef.current?.close();
    };
  }, []);

  const run = useCallback(async () => {
    await fetch(`${API}/api/run`, { method: "POST" });
  }, []);
  const reset = useCallback(async () => {
    const r = await fetch(`${API}/api/reset`, { method: "POST" });
    setState(await r.json());
  }, []);

  return { state, connected, run, reset };
}
