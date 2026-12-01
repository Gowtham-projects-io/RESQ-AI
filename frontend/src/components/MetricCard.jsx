import React from "react";

export function MetricCard({ label, value, subtitle, icon: Icon, accent = "cyan" }) {
  const accentMap = {
    cyan: "text-cyan-400 border-cyan-500/20",
    red: "text-red-400 border-red-500/30",
    amber: "text-amber-400 border-amber-500/30",
    green: "text-emerald-400 border-emerald-500/30",
  };
  return (
    <div className={`bg-[#0c1a2e] border ${accentMap[accent] || accentMap.cyan} rounded-xl p-4 shadow-sm`}>
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs uppercase tracking-wider text-slate-400 font-medium">{label}</span>
        {Icon && <Icon className={`w-4 h-4 shrink-0 ${accentMap[accent]?.split(" ")[0]}`} aria-hidden="true" />}
      </div>
      <div className="mt-2 text-2xl font-bold text-white tabular-nums">{value ?? "—"}</div>
      {subtitle && <p className="mt-1 text-xs text-slate-400 leading-snug">{subtitle}</p>}
    </div>
  );
}
