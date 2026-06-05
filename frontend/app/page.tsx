"use client";

import { useState } from "react";
import { useOml } from "@/lib/api";
import { Header } from "@/components/Header";
import { GraphView } from "@/components/GraphView";
import { Timeline } from "@/components/Timeline";
import { WorkflowBrief } from "@/components/WorkflowBrief";
import { ActionsPanel, BottlenecksPanel, GapsPanel } from "@/components/Panels";

export default function Page() {
  const { state, connected, run, reset } = useOml();
  const [selected, setSelected] = useState<string | null>(null);

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-ink">
      <Header state={state} connected={connected} onRun={run} onReset={reset} />

      {!state ? (
        <div className="grid flex-1 place-items-center text-sm text-slate-500">
          {connected ? "Loading operational state…" : "Connecting to the memory layer…"}
        </div>
      ) : (
        <>
          <div className="flex min-h-0 flex-1 gap-2 p-2">
            {/* Memory graph */}
            <div className="relative min-w-0 flex-1 overflow-hidden rounded-xl border border-edge bg-panel">
              <div className="absolute left-3 top-3 z-10 rounded-lg border border-edge bg-panel/90 px-3 py-2 backdrop-blur">
                <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-300">
                  Operational Memory Graph
                </div>
                <div className="text-[10px] text-slate-500">
                  customers · workflows · steps · owners · gaps · recovery
                </div>
              </div>
              <Legend />
              <GraphView state={state} />
            </div>

            {/* Right intelligence sidebar */}
            <div className="flex w-[300px] shrink-0 flex-col gap-2">
              <div className="min-h-0 flex-[3]">
                <WorkflowBrief state={state} selected={selected} onSelect={setSelected} />
              </div>
              <div className="min-h-0 flex-[2]">
                <BottlenecksPanel items={state.bottlenecks} />
              </div>
            </div>
            <div className="flex w-[320px] shrink-0 flex-col gap-2">
              <div className="min-h-0 flex-1">
                <GapsPanel gaps={state.gaps} />
              </div>
              <div className="min-h-0 flex-1">
                <ActionsPanel actions={state.actions} />
              </div>
            </div>
          </div>

          <div className="px-2 pb-2">
            <Timeline state={state} />
          </div>
        </>
      )}
    </div>
  );
}

function Legend() {
  const items: [string, string][] = [
    ["#5b8cff", "active"],
    ["#34d399", "done / action"],
    ["#fbbf24", "blocked"],
    ["#f43f5e", "stalled / gap"],
    ["#64748b", "pending"],
  ];
  return (
    <div className="absolute bottom-3 right-3 z-10 flex flex-col gap-1 rounded-lg border border-edge bg-panel/90 px-3 py-2 backdrop-blur">
      {items.map(([c, l]) => (
        <div key={l} className="flex items-center gap-2 text-[10px] text-slate-400">
          <span className="h-2 w-2 rounded-full" style={{ background: c }} />
          {l}
        </div>
      ))}
    </div>
  );
}
