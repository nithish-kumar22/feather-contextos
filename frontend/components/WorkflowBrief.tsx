"use client";

import type { OmlState } from "@/lib/api";
import { riskColor } from "@/lib/ui";

export function WorkflowBrief({
  state,
  selected,
  onSelect,
}: {
  state: OmlState;
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const wfIds = state.workflows.map((w) => w.id);
  const active = selected && wfIds.includes(selected) ? selected : wfIds[0];
  const r = active ? state.reasoning[active] : undefined;

  return (
    <section className="flex min-h-0 flex-col rounded-xl border border-edge bg-panel">
      <div className="flex items-center gap-1.5 border-b border-edge px-2.5 py-2">
        <h2 className="mr-1 text-[11px] font-semibold uppercase tracking-wider text-slate-300">
          Persistent Context
        </h2>
        {state.workflows.map((w) => (
          <button
            key={w.id}
            onClick={() => onSelect(w.id)}
            className={`rounded-md px-2 py-1 text-[10px] font-medium ${
              w.id === active
                ? "bg-accent/15 text-accent"
                : "text-slate-500 hover:text-slate-300"
            }`}
          >
            {w.customer_name}
          </button>
        ))}
      </div>

      {!r ? (
        <div className="grid flex-1 place-items-center text-[11px] text-slate-600">
          No workflow selected.
        </div>
      ) : (
        <div className="min-h-0 flex-1 overflow-y-auto p-3">
          <div className="flex items-center gap-3">
            <Metric label="Status" value={r.status} />
            <Metric label="Progress" value={r.progress} />
            <Metric label="Risk" value={r.risk_score.toFixed(0)} color={riskColor(r.risk_score)} />
            <Metric
              label="Sentiment"
              value={`${r.sentiment >= 0 ? "+" : ""}${r.sentiment.toFixed(2)}`}
              color={r.sentiment < 0 ? "#fb7185" : "#34d399"}
            />
          </div>

          <p className="mt-3 rounded-lg border border-edge bg-panel2 p-2.5 text-[12px] leading-snug text-slate-200">
            {r.current_state}
          </p>

          <div className="mt-2 rounded-lg border border-accent/30 bg-accent/5 p-2.5">
            <div className="text-[9px] uppercase tracking-wider text-accent">Likely next action</div>
            <div className="mt-0.5 text-[12px] text-slate-100">{r.likely_next_action}</div>
          </div>

          {r.blockers.length > 0 && (
            <Block title="Blockers">
              {r.blockers.map((b, i) => (
                <li key={i} className="text-[11px] text-bad">
                  ▲ {b}
                </li>
              ))}
            </Block>
          )}
          {r.open_decisions.length > 0 && (
            <Block title="Open decisions">
              {r.open_decisions.map((b, i) => (
                <li key={i} className="text-[11px] text-warn">
                  • {b}
                </li>
              ))}
            </Block>
          )}

          <div className="mt-3 text-[9px] uppercase tracking-wider text-slate-500">
            Reasoning chain (operational memory)
          </div>
          <ol className="mt-1 space-y-1 border-l border-edge pl-3">
            {r.reasoning_chain.map((c, i) => (
              <li key={i} className="relative text-[10px] leading-snug text-slate-400">
                <span className="absolute -left-[15px] top-1.5 h-1.5 w-1.5 rounded-full bg-edge" />
                {c}
              </li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}

function Metric({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div>
      <div className="text-[8px] uppercase tracking-wider text-slate-500">{label}</div>
      <div className="text-[13px] font-semibold" style={{ color: color ?? "#e5e9f0" }}>
        {value}
      </div>
    </div>
  );
}

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mt-3">
      <div className="text-[9px] uppercase tracking-wider text-slate-500">{title}</div>
      <ul className="mt-1 space-y-0.5">{children}</ul>
    </div>
  );
}
