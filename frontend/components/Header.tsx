"use client";

import type { OmlState } from "@/lib/api";
import { fmtTime } from "@/lib/ui";

const SYSTEMS = ["CRM", "Email", "Slack", "Tickets"];

export function Header({
  state,
  connected,
  onRun,
  onReset,
}: {
  state: OmlState | null;
  connected: boolean;
  onRun: () => void;
  onReset: () => void;
}) {
  const running = state?.running ?? false;
  return (
    <header className="flex items-center gap-4 border-b border-edge bg-panel px-5 py-3">
      <div className="flex items-center gap-3">
        <div className="grid h-9 w-9 place-items-center rounded-lg bg-accent/15 text-accent">
          <span className="text-lg">◎</span>
        </div>
        <div>
          <div className="text-sm font-semibold tracking-tight text-slate-100">
            ContextOS <span className="text-slate-500">·</span>{" "}
            <span className="text-slate-400">Operational Memory Layer</span>
          </div>
          <div className="text-[11px] text-slate-500">
            Persistent workflow intelligence across fragmented enterprise systems
          </div>
        </div>
      </div>

      <div className="ml-2 hidden items-center gap-1.5 lg:flex">
        {SYSTEMS.map((s) => (
          <span
            key={s}
            className="rounded-md border border-edge bg-panel2 px-2 py-1 text-[10px] text-slate-400"
          >
            {s}
          </span>
        ))}
        <span className="text-slate-600">→</span>
        <span className="rounded-md border border-accent/40 bg-accent/10 px-2 py-1 text-[10px] text-accent">
          Memory Layer
        </span>
      </div>

      <div className="ml-auto flex items-center gap-4">
        {state?.insight && (
          <div className="hidden max-w-[420px] truncate text-[11px] text-slate-400 xl:block">
            {state.insight}
          </div>
        )}
        <div className="flex items-center gap-2 text-[11px]">
          <span className={`h-2 w-2 rounded-full ${connected ? "bg-good" : "bg-bad"}`} />
          <span className="text-slate-400">{connected ? "live" : "offline"}</span>
        </div>
        <div className="rounded-md border border-edge bg-panel2 px-2.5 py-1 font-mono text-[11px] text-slate-300">
          ⏱ {fmtTime(state?.virtual_now ?? null)}
        </div>
        <button
          onClick={onRun}
          disabled={running}
          className="rounded-md bg-accent px-3 py-1.5 text-xs font-semibold text-white shadow disabled:opacity-40"
        >
          {running ? "Running…" : "▶ Run scenario"}
        </button>
        <button
          onClick={onReset}
          className="rounded-md border border-edge bg-panel2 px-3 py-1.5 text-xs font-medium text-slate-300 hover:border-slate-500"
        >
          Reset
        </button>
      </div>
    </header>
  );
}
