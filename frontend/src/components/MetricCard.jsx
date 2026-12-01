import React from "react";

export function MetricCard({ label, value, subtitle, icon: Icon, accent = "teal" }) {
  const accentMap = {
    teal: { border: "border-[#DFE6E2]", iconBg: "bg-[#B8D8CC]/45 text-[#245B57]" },
    cyan: { border: "border-[#DFE6E2]", iconBg: "bg-[#B8D8CC]/45 text-[#245B57]" },
    red: { border: "border-[#E76F51]/45", iconBg: "bg-[#E76F51]/15 text-[#E76F51]" },
    amber: { border: "border-[#E9B44C]/55", iconBg: "bg-[#E9B44C]/20 text-[#8F6008]" },
    green: { border: "border-[#43866A]/45", iconBg: "bg-[#43866A]/15 text-[#43866A]" },
  };
  const cfg = accentMap[accent] || accentMap.teal;
  return (
    <div className={`bg-[#FFFFFF] border ${cfg.border} rounded-2xl p-4 shadow-sm`}>
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs uppercase tracking-wider text-[#546E7A] font-semibold">{label}</span>
        {Icon && (
          <div className={`p-1.5 rounded-lg ${cfg.iconBg}`}>
            <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
          </div>
        )}
      </div>
      <div className="mt-2 text-2xl font-bold text-[#263238] tabular-nums">{value ?? "—"}</div>
      {subtitle && <p className="mt-1 text-xs text-[#546E7A] leading-snug">{subtitle}</p>}
    </div>
  );
}
