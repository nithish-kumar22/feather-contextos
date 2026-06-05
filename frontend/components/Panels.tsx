"use client";

import type { ActionItem, Bottleneck, Gap, OmlState } from "@/lib/api";
import { fmtTime, riskColor, SEVERITY_COLOR, titleCase } from "@/lib/ui";

export function Panel({
  title,
  count,
  accent,
  children,
}: {
  title: string;
  count?: number;
  accent?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="flex min-h-0 flex-col rounded-xl border border-edge bg-panel">
      <div className="flex items-center justify-between border-b border-edge px-3 py-2">
        <h2 className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
          {title}
        </h2>
        {count !== undefined && (
          <span
            className="rounded-full px-2 text-[10px] font-bold"
            style={{ background: `${accent ?? "#5b8cff"}22`, color: accent ?? "#5b8cff" }}
          >
            {count}
          </span>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-2.5">{children}</div>
    </section>
  );
}

export function GapsPanel({ gaps }: { gaps: Gap[] }) {
  const open = gaps.filter((g) => !g.resolved);
  const resolved = gaps.filter((g) => g.resolved);
  return (
    <Panel title="Operational Gaps" count={open.length} accent="#fb7185">
      {gaps.length === 0 && <Empty>No gaps detected yet — run the scenario.</Empty>}
      <div className="space-y-2">
        {open.map((g) => (
          <GapCard key={g.id} g={g} />
        ))}
        {resolved.length > 0 && (
          <div className="pt-1 text-[9px] uppercase tracking-wider text-slate-600">
            Recovered ({resolved.length})
          </div>
        )}
        {resolved.map((g) => (
          <GapCard key={g.id} g={g} muted />
        ))}
      </div>
    </Panel>
  );
}

function GapCard({ g, muted }: { g: Gap; muted?: boolean }) {
  const color = SEVERITY_COLOR[g.severity] ?? "#fb7185";
  return (
    <div
      className={`rounded-lg border bg-panel2 p-2.5 ${muted ? "opacity-50" : ""}`}
      style={{ borderColor: muted ? "#222b3d" : `${color}66` }}
    >
      <div className="flex items-center gap-2">
        <span
          className="rounded px-1.5 py-0.5 text-[8px] font-bold uppercase"
          style={{ background: `${color}22`, color }}
        >
          {titleCase(g.type)}
        </span>
        {muted && <span className="text-[9px] text-good">✓ recovered</span>}
        <span className="ml-auto font-mono text-[9px] text-slate-500">
          {fmtTime(g.detected_at)}
        </span>
      </div>
      <div className="mt-1 text-xs font-semibold text-slate-100">{g.title}</div>
      <div className="mt-0.5 text-[11px] leading-snug text-slate-400">{g.detail}</div>
      {g.evidence.length > 0 && !muted && (
        <ul className="mt-1.5 space-y-0.5 border-l border-edge pl-2">
          {g.evidence.map((e, i) => (
            <li key={i} className="text-[10px] text-slate-500">
              • {e}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const ACTION_ICON: Record<string, string> = {
  escalation: "↑",
  reminder: "⏰",
  summary: "▤",
  draft_email: "✉",
  reassign: "⇄",
  notify_owner: "🔔",
};

export function ActionsPanel({ actions }: { actions: ActionItem[] }) {
  const list = [...actions].reverse();
  return (
    <Panel title="Autonomous Recovery" count={actions.length} accent="#34d399">
      {actions.length === 0 && <Empty>Agents will act here when gaps appear.</Empty>}
      <div className="space-y-2">
        {list.map((a) => (
          <div key={a.id} className="rounded-lg border border-good/30 bg-good/5 p-2.5">
            <div className="flex items-center gap-2">
              <span className="grid h-5 w-5 place-items-center rounded bg-good/20 text-[11px] text-good">
                {ACTION_ICON[a.type] ?? "✓"}
              </span>
              <span className="text-[8px] font-bold uppercase tracking-wide text-good">
                {titleCase(a.type)}
              </span>
              {a.target && <span className="text-[10px] text-slate-400">→ {a.target}</span>}
              <span className="ml-auto font-mono text-[9px] text-slate-500">{fmtTime(a.ts)}</span>
            </div>
            <div className="mt-1 text-xs font-medium text-slate-100">{a.title}</div>
            {a.body && (
              <div className="mt-1 whitespace-pre-wrap rounded bg-ink/60 p-1.5 text-[10px] leading-snug text-slate-400">
                {a.body}
              </div>
            )}
          </div>
        ))}
      </div>
    </Panel>
  );
}

export function BottlenecksPanel({ items }: { items: Bottleneck[] }) {
  return (
    <Panel title="Bottleneck Prediction" count={items.length} accent="#fbbf24">
      {items.length === 0 && <Empty>No predicted bottlenecks.</Empty>}
      <div className="space-y-2">
        {items.map((b) => (
          <div key={b.scope} className="rounded-lg border border-edge bg-panel2 p-2.5">
            <div className="flex items-center gap-2">
              <span className="text-[9px] uppercase tracking-wide text-slate-500">
                {b.scope.split(":")[0]}
              </span>
              <span className="text-xs font-semibold text-slate-100">{b.label}</span>
              <span
                className="ml-auto font-mono text-[11px] font-bold"
                style={{ color: riskColor(b.risk) }}
              >
                {b.risk.toFixed(0)}
              </span>
            </div>
            <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-ink">
              <div
                className="h-full rounded-full"
                style={{ width: `${b.risk}%`, background: riskColor(b.risk) }}
              />
            </div>
            <div className="mt-1 text-[10px] text-slate-400">{b.reason}</div>
          </div>
        ))}
      </div>
    </Panel>
  );
}

function Empty({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid h-full min-h-[80px] place-items-center px-4 text-center text-[11px] text-slate-600">
      {children}
    </div>
  );
}
