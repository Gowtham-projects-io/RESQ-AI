import React from "react";
import { NavLink } from "react-router-dom";
import { Bot, FileBarChart, Home, Map as MapIcon, Menu, Upload, X } from "lucide-react";
import { NAV_ITEMS } from "../desktop/DesktopSidebar";

const MOBILE_PRIMARY = [
  { to: "/", label: "Home", icon: Home },
  { to: "/map", label: "Map", icon: MapIcon },
  { to: "/upload", label: "Upload", icon: Upload },
  { to: "/agents", label: "AI Analysis", icon: Bot },
  { to: "/reports", label: "Reports", icon: FileBarChart },
];

export function MobileBottomNav() {
  return (
    <nav
      aria-label="Mobile Primary Navigation"
      className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-[#FFFFFF]/95 backdrop-blur border-t border-[#DFE6E2] shadow-[0_-2px_10px_rgba(38,50,56,0.06)] grid grid-cols-5 h-16 px-1"
    >
      {MOBILE_PRIMARY.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              `flex flex-col items-center justify-center gap-0.5 text-[11px] font-medium rounded-lg ${
                isActive ? "text-[#245B57] font-semibold" : "text-[#546E7A] hover:text-[#263238]"
              }`
            }
          >
            <Icon className="w-5 h-5" aria-hidden="true" />
            <span className="truncate max-w-full px-0.5">{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}

export function MobileSecondaryDrawer({ open, onClose }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 md:hidden flex" role="dialog" aria-modal="true" aria-label="All RESQ-AI sections">
      <div className="fixed inset-0 bg-[#263238]/40" onClick={onClose} />
      <div className="relative w-72 max-w-[85vw] bg-[#FFFFFF] border-r border-[#DFE6E2] h-full flex flex-col z-10 shadow-xl">
        <div className="h-14 px-4 flex items-center justify-between border-b border-[#DFE6E2]">
          <span className="font-bold text-[#245B57] text-sm">RESQ-AI Modules</span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close menu"
            className="p-2 rounded-lg text-[#455A64] hover:bg-[#F7F9F7] min-w-[40px] min-h-[40px] flex items-center justify-center"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-3 rounded-xl text-sm font-medium min-h-[44px] ${
                    isActive
                      ? "bg-[#245B57] text-white"
                      : "text-[#263238] hover:bg-[#B8D8CC]/35"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </div>
      </div>
    </div>
  );
}

export function MobileMenuTrigger({ onOpen }) {
  return (
    <button
      type="button"
      onClick={onOpen}
      aria-label="Open navigation menu"
      className="lg:hidden p-2 rounded-lg text-[#263238] hover:bg-[#F7F9F7] min-w-[40px] min-h-[40px] flex items-center justify-center"
    >
      <Menu className="w-5 h-5" />
    </button>
  );
}
