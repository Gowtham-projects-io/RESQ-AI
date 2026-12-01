import React from "react";

export function PriorityBadge({ level }) {
  const norm = String(level || "MEDIUM").toUpperCase();
  const cls =
    norm === "HIGH"
      ? "bg-[#E76F51]/15 text-[#9E351B] border-[#E76F51]/50"
      : norm === "LOW"
      ? "bg-[#43866A]/15 text-[#1F513C] border-[#43866A]/50"
      : "bg-[#E9B44C]/20 text-[#6E4B0A] border-[#E9B44C]/60";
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
      ? "bg-[#43866A]/15 text-[#1F513C] border-[#43866A]/45"
      : s === "loading" || s === "processing"
      ? "bg-[#B8D8CC]/45 text-[#245B57] border-[#245B57]/35"
      : s === "error"
      ? "bg-[#E76F51]/15 text-[#9E351B] border-[#E76F51]/45"
      : "bg-[#F7F9F7] text-[#455A64] border-[#DFE6E2]";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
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
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${
        connected
          ? "bg-[#43866A]/15 text-[#1F513C] border-[#43866A]/45"
          : "bg-[#E9B44C]/20 text-[#6E4B0A] border-[#E9B44C]/60"
      }`}
    >
      <span className={`w-2 h-2 rounded-full ${connected ? "bg-[#43866A]" : "bg-[#E9B44C]"}`} />
      <span className="truncate max-w-[160px] sm:max-w-none">
        {connected ? "NavIC Connected" : "NavIC Not Connected"}
      </span>
    </span>
  );
}
