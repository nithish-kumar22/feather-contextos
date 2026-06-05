"use client";

import { useEffect, useRef, useState } from "react";
import type { OmlState, TimelineFrame } from "@/lib/api";
import { fmtTime, SEVERITY_COLOR } from "@/lib/ui";

const KIND_META: Record<string, { color: string; icon: string }> = {
  event: { color: "#5b8cff", icon: "•" },
  gap: { color: "#fb7185", icon: "▲" },
  action: { color: "#34d399", icon: "✓" },
};

export function Timeline({ state }: { state: OmlState }) {
  const max = state.max_seq;
  const [live, setLive] = useState(true);
  const [seq, setSeq] = useState(max);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (live) setSeq(max);
  }, [max, live]);

  useEffect(() => {
    if (live && scrollRef.current) {
      scrollRef.current.scrollLeft = scrollRef.current.scrollWidth;
    }
  }, [seq, live]);

  const frames = state.timeline.filter((f) => f.seq <= seq);

  return (
    <div className="flex flex-col rounded-xl border border-edge bg-panel">
      <div className="flex items-center gap-3 border-b border-edge px-3 py-2">
        <h2 className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
          Operational Timeline
        </h2>
        <span className="text-[10px] text-slate-500">· Memory Replay</span>
        <div className="ml-auto flex items-center gap-3">
          <span className="font-mono text-[10px] text-slate-500">
            {seq}/{max}
          </span>
          <input
            type="range"
            min={0}
            max={Math.max(max, 1)}
            value={seq}
            onChange={(e) => {
              const v = Number(e.target.value);
              setSeq(v);
              setLive(v >= max);
            }}
            className="w-48 accent-accent"
          />
          <button
            onClick={() => setLive(true)}
            className={`flex items-center gap-1 rounded-md px-2 py-1 text-[10px] font-semibold ${
              live ? "bg-good/15 text-good" : "border border-edge text-slate-400"
            }`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${live ? "bg-good" : "bg-slate-500"}`} />
            LIVE
          </button>
        </div>
      </div>

      <div ref={scrollRef} className="flex items-stretch gap-0 overflow-x-auto px-3 py-3">
        {frames.length === 0 && (
          <div className="py-4 text-[11px] text-slate-600">
            Run the scenario to populate the operational timeline.
          </div>
        )}
        {frames.map((f, i) => (
          <FrameCard key={f.seq} f={f} last={i === frames.length - 1} />
        ))}
      </div>
    </div>
  );
}

function FrameCard({ f, last }: { f: TimelineFrame; last: boolean }) {
  const meta = KIND_META[f.kind];
  const color = f.kind === "gap" && f.severity ? SEVERITY_COLOR[f.severity] ?? meta.color : meta.color;
  return (
    <div className="flex shrink-0 items-center">
      <div
        className="w-[150px] rounded-lg border bg-panel2 p-2"
        style={{ borderColor: `${color}55` }}
      >
        <div className="flex items-center gap-1.5">
          <span style={{ color }}>{meta.icon}</span>
          <span className="font-mono text-[9px] text-slate-500">{fmtTime(f.ts)}</span>
          <span
            className="ml-auto text-[7px] font-bold uppercase tracking-wide"
            style={{ color }}
          >
            {f.kind}
          </span>
        </div>
        <div className="mt-1 line-clamp-2 text-[10px] font-medium leading-tight text-slate-200">
          {f.title}
        </div>
      </div>
      {!last && <div className="h-px w-4" style={{ background: "#2a3650" }} />}
    </div>
  );
}
