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
        collapsed ? "w-64 fixed inset-y-0 left-0 z-40 shadow-xl" : "w-64 shrink-0"
      } bg-[#FFFFFF] border-r border-[#DFE6E2] flex flex-col h-full`}
    >
      <div className="h-14 px-4 flex items-center justify-between border-b border-[#DFE6E2]">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#245B57] text-white flex items-center justify-center shadow-sm">
            <Activity className="w-4 h-4" aria-hidden="true" />
          </div>
          <div>
            <span className="font-bold tracking-wide text-[#263238] text-sm">RESQ-AI</span>
            <p className="text-[10px] text-[#245B57] font-semibold uppercase tracking-wider">Chennai CMA Ops</p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation sidebar"
            className="p-2 rounded-lg text-[#455A64] hover:bg-[#F7F9F7] lg:hidden"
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
                `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors min-h-[40px] ${
                  isActive
                    ? "bg-[#245B57] text-white shadow-sm"
                    : "text-[#263238] hover:bg-[#B8D8CC]/35 hover:text-[#245B57]"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-3 m-3 rounded-xl bg-[#F7F9F7] border border-[#DFE6E2] text-[11px] text-[#455A64] space-y-0.5">
        <div className="font-semibold text-[#245B57]">NAVIC_ONLY Positioning</div>
        <div>No GPS / Multi-GNSS fallback</div>
      </div>
    </aside>
  );
}
