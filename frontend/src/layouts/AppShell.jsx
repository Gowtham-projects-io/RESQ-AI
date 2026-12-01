import React, { useState } from "react";
import { Download, RefreshCw, WifiOff } from "lucide-react";
import { DesktopSidebar } from "../desktop/DesktopSidebar";
import { MobileBottomNav, MobileMenuTrigger, MobileSecondaryDrawer } from "../mobile/MobileNav";
import { NavicStatusPill } from "../components/StatusBadges";
import { useOnlineStatus } from "../hooks/useOnlineStatus";
import { usePwaInstall } from "../hooks/usePwaInstall";
import { useResponsive } from "../hooks/useResponsive";

export function AppShell({
  children,
  zones,
  selectedZone,
  onSelectZone,
  navicStatus,
  backendError,
  onRetryBackend,
}) {
  const { isMobile, isTablet } = useResponsive();
  const online = useOnlineStatus();
  const { canInstall, promptInstall } = usePwaInstall();
  const [tabletDrawer, setTabletDrawer] = useState(false);
  const [mobileDrawer, setMobileDrawer] = useState(false);

  return (
    <div className="min-h-screen flex bg-[#07111e] text-slate-100">
      {/* Desktop (>1024px) fixed sidebar */}
      <div className="hidden lg:block sticky top-0 h-screen">
        <DesktopSidebar collapsed={false} />
      </div>

      {/* Tablet (768px-1024px) collapsible sidebar */}
      {isTablet && tabletDrawer && (
        <div className="fixed inset-0 z-50 hidden md:flex lg:hidden">
          <div className="fixed inset-0 bg-black/60" onClick={() => setTabletDrawer(false)} />
          <DesktopSidebar collapsed onClose={() => setTabletDrawer(false)} />
        </div>
      )}

      {/* Mobile (<768px) secondary navigation drawer */}
      <MobileSecondaryDrawer open={mobileDrawer} onClose={() => setMobileDrawer(false)} />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Top bar */}
        <header className="sticky top-0 z-20 h-14 px-3 sm:px-6 bg-[#091526]/95 backdrop-blur border-b border-slate-800 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <MobileMenuTrigger
              onOpen={() => {
                if (isMobile) setMobileDrawer(true);
                else setTabletDrawer(true);
              }}
            />
            <span className="font-bold text-sm text-white lg:hidden truncate">RESQ-AI</span>
            <label htmlFor="cma-zone-select" className="sr-only">
              Select Chennai CMA Zone
            </label>
            <select
              id="cma-zone-select"
              value={selectedZone}
              onChange={(e) => onSelectZone(e.target.value)}
              className="bg-[#0c1a2e] border border-slate-700 text-slate-100 text-xs sm:text-sm rounded-lg px-2.5 py-1.5 min-h-[36px] max-w-[165px] sm:max-w-[230px]"
            >
              <option value="">All CMA (~5,904 km²)</option>
              {zones.map((z) => (
                <option key={z.zone_name} value={z.zone_name}>
                  {z.zone_name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <NavicStatusPill status={navicStatus} />
            {canInstall && (
              <button
                type="button"
                onClick={promptInstall}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold min-h-[36px]"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Install App</span>
              </button>
            )}
          </div>
        </header>

        {/* Offline or backend unreachable banner */}
        {(!online || backendError) && (
          <div
            role="alert"
            className="px-4 py-2 bg-amber-950/70 border-b border-amber-500/40 text-amber-200 text-xs flex flex-wrap items-center justify-between gap-2"
          >
            <div className="flex items-center gap-2">
              <WifiOff className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>
                {!online
                  ? "Offline mode: AI inference and live NavIC telemetry require network & backend connectivity."
                  : `Backend connectivity issue: ${backendError}`}
              </span>
            </div>
            {onRetryBackend && (
              <button
                type="button"
                onClick={onRetryBackend}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-amber-600 hover:bg-amber-500 text-white font-semibold"
              >
                <RefreshCw className="w-3 h-3" aria-hidden="true" />
                Retry
              </button>
            )}
          </div>
        )}

        <main className="flex-1 p-3 sm:p-5 lg:p-6 pb-20 md:pb-6 max-w-full overflow-x-hidden">
          {children}
        </main>
      </div>

      {/* Mobile bottom bar */}
      <MobileBottomNav />
    </div>
  );
}
