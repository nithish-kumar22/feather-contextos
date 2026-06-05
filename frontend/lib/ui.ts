export const STATUS_COLOR: Record<string, string> = {
  done: "#34d399",
  in_progress: "#5b8cff",
  pending: "#64748b",
  blocked: "#fbbf24",
  stalled: "#f43f5e",
  at_risk: "#fb7185",
  active: "#5b8cff",
  completed: "#34d399",
};

export const SEVERITY_COLOR: Record<string, string> = {
  low: "#64748b",
  medium: "#fbbf24",
  high: "#fb7185",
  critical: "#f43f5e",
};

export function riskColor(risk: number): string {
  if (risk >= 60) return "#f43f5e";
  if (risk >= 40) return "#fb7185";
  if (risk >= 20) return "#fbbf24";
  return "#34d399";
}

export function fmtTime(iso: string | null): string {
  if (!iso) return "--:--";
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function titleCase(s: string): string {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
