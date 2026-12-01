import React from "react";

export function PriorityBadge({ level }) {
  const norm = String(level || "MEDIUM").toUpperCase();
  const cls =
    norm === "HIGH"
      ? "bg-red-500/20 text-red-300 border-red-500/50"
      : norm === "LOW"
      ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/50"
      : "bg-amber-500/20 text-amber-300 border-amber-500/50";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {norm}
    </span>
  );
}

export function ModelStatusBadge({ status }) {
  const s = String(status || "not_installed").toLowerCase();
  const cls =
    s === "ready" || s === "installed"
      ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
      : s === "loading" || s === "processing"
      ? "bg-cyan-500/20 text-cyan-300 border-cyan-500/40"
      : s === "error"
      ? "bg-red-500/20 text-red-300 border-red-500/40"
      : "bg-slate-700/60 text-slate-300 border-slate-600";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${cls}`}>
      {s.replaceAll("_", " ")}
    </span>
  );
}

export function NavicStatusPill({ status }) {
  const connected = Boolean(status?.connected);
  return (
    <span
      role="status"
      aria-live="polite"
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
        connected
          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
          : "bg-amber-500/15 text-amber-300 border-amber-500/40"
      }`}
    >
      <span className={`w-2 h-2 rounded-full ${connected ? "bg-emerald-400" : "bg-amber-400"}`} />
      <span className="truncate max-w-[180px] sm:max-w-none">
        {connected ? "NavIC Connected" : "NavIC Not Connected"}
      </span>
    </span>
  );
}
