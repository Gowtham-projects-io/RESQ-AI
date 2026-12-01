import React from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  Bot,
  Building2,
  Compass,
  Cpu,
  FileBarChart,
  Home,
  Map as MapIcon,
  ScanSearch,
  Settings,
  ShieldAlert,
  Upload,
  Waves,
  X,
} from "lucide-react";

export const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: Home, group: "primary" },
  { to: "/map", label: "Chennai Map", icon: MapIcon, group: "primary" },
  { to: "/upload", label: "Data Upload", icon: Upload, group: "primary" },
  { to: "/detect", label: "Object Detection", icon: ScanSearch, group: "ai" },
  { to: "/flood", label: "Flood Analysis", icon: Waves, group: "ai" },
  { to: "/damage", label: "Building Damage", icon: Building2, group: "ai" },
  { to: "/navic", label: "NavIC Positioning", icon: Compass, group: "ops" },
  { to: "/agents", label: "AI Agents", icon: Bot, group: "ai" },
  { to: "/response", label: "Emergency Response", icon: ShieldAlert, group: "ops" },
  { to: "/reports", label: "Reports & Exports", icon: FileBarChart, group: "primary" },
  { to: "/models", label: "Model Management", icon: Cpu, group: "ops" },
  { to: "/settings", label: "Settings", icon: Settings, group: "ops" },
];

export function DesktopSidebar({ collapsed, onClose }) {
  return (
    <aside
      aria-label="Primary Sidebar Navigation"
      className={`${
        collapsed ? "w-64 fixed inset-y-0 left-0 z-40 shadow-2xl" : "w-64 shrink-0"
      } bg-[#091526] border-r border-slate-800 flex flex-col h-full`}
    >
      <div className="h-14 px-4 flex items-center justify-between border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <Activity className="w-5 h-5 text-cyan-400" aria-hidden="true" />
          <div>
            <span className="font-bold tracking-wide text-white text-sm">RESQ-AI</span>
            <p className="text-[10px] text-cyan-400/90 uppercase tracking-wider">Chennai CMA Ops</p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation sidebar"
            className="p-2 rounded-lg text-slate-300 hover:bg-slate-800 lg:hidden"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto p-3 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors min-h-[40px] ${
                  isActive
                    ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/30"
                    : "text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-3 border-t border-slate-800 text-[11px] text-slate-400 space-y-1">
        <div className="font-semibold text-cyan-300">NAVIC_ONLY Positioning</div>
        <div>No GPS / Multi-GNSS fallback</div>
      </div>
    </aside>
  );
}
