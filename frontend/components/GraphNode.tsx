"use client";

import { Handle, Position } from "@xyflow/react";
import { STATUS_COLOR, SEVERITY_COLOR } from "@/lib/ui";

export interface OmlNodeData {
  kind: string;
  label: string;
  status: string | null;
  sub?: string;
  [key: string]: unknown;
}

const KIND_ICON: Record<string, string> = {
  customer: "◍",
  workflow: "⛓",
  step: "▢",
  owner: "◇",
  gap: "▲",
  action: "✓",
  system: "▣",
};

export function OmlNode({ data }: { data: OmlNodeData }) {
  const { kind, label, status, sub } = data;

  let border = "#2a3650";
  let bg = "#161d2b";
  let glow = "";

  if (kind === "gap") {
    border = SEVERITY_COLOR[status ?? "medium"] ?? "#fb7185";
    bg = "#1b1420";
    glow = `0 0 0 1px ${border}55, 0 0 18px ${border}40`;
  } else if (kind === "action") {
    border = "#34d399";
    bg = "#0f1c19";
    glow = `0 0 0 1px #34d39955`;
  } else if (kind === "step" || kind === "workflow" || kind === "customer") {
    border = STATUS_COLOR[status ?? "pending"] ?? "#2a3650";
  } else if (kind === "owner") {
    border = "#3b4a6b";
  } else if (kind === "system") {
    border = "#2a3650";
    bg = "#0f1623";
  }

  const isPulse = kind === "gap";

  return (
    <div
      className={`rounded-lg px-3 py-2 text-[11px] leading-tight ${isPulse ? "animate-pulse" : ""}`}
      style={{
        background: bg,
        border: `1.5px solid ${border}`,
        boxShadow: glow,
        minWidth: 130,
        maxWidth: 180,
      }}
    >
      <Handle type="target" position={Position.Left} style={{ background: border, width: 6, height: 6 }} />
      <div className="flex items-center gap-1.5">
        <span style={{ color: border }}>{KIND_ICON[kind] ?? "•"}</span>
        <span className="uppercase tracking-wide text-[8px] text-slate-500">{kind}</span>
        {status && kind !== "owner" && (
          <span
            className="ml-auto rounded px-1 text-[8px] font-semibold uppercase"
            style={{ color: border, background: `${border}1a` }}
          >
            {status}
          </span>
        )}
      </div>
      <div className="mt-1 font-medium text-slate-100">{label}</div>
      {sub && <div className="mt-0.5 text-[9px] text-slate-400">{sub}</div>}
      <Handle type="source" position={Position.Right} style={{ background: border, width: 6, height: 6 }} />
    </div>
  );
}
