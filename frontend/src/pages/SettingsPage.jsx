import React from "react";
import { Download, ShieldCheck } from "lucide-react";
import { usePwaInstall } from "../hooks/usePwaInstall";

export default function SettingsPage({ health }) {
  const { canInstall, installed, promptInstall } = usePwaInstall();

  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-[#263238]">System Settings & PWA Information</h1>
        <p className="text-xs sm:text-sm text-[#546E7A]">
          Security, positioning policy, and Progressive Web App installation state.
        </p>
      </div>

      <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 space-y-2 text-xs sm:text-sm shadow-sm">
        <h2 className="font-semibold text-[#263238] flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-[#245B57]" /> Positioning & Security Policy
        </h2>
        <div className="text-[#263238]">Positioning System: <strong>{health?.positioning_system || "NAVIC_ONLY"}</strong></div>
        <div className="text-[#263238]">GPS Enabled: <strong>{String(health?.gps_enabled ?? false)}</strong></div>
        <div className="text-[#263238]">Multi-Constellation Enabled: <strong>{String(health?.multi_constellation_enabled ?? false)}</strong></div>
        <div className="text-[#546E7A] text-xs pt-1">
          API secrets stay exclusively on the FastAPI backend. Browser geolocation is never invoked.
        </div>
      </section>

      <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 space-y-3 text-xs sm:text-sm shadow-sm">
        <h2 className="font-semibold text-[#263238]">PWA Installation</h2>
        <p className="text-[#546E7A]">
          RESQ-AI can be installed on supported desktop, Android, and iOS/iPadOS browsers. Note that PWA standalone installation capabilities vary by OS and browser and are not identical to native OS binaries on all devices.
        </p>
        {canInstall && (
          <button
            type="button"
            onClick={promptInstall}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#245B57] hover:bg-[#1B4643] text-white font-semibold min-h-[44px]"
          >
            <Download className="w-4 h-4" /> Install RESQ-AI PWA
          </button>
        )}
        {installed && <p className="text-[#43866A] font-semibold">RESQ-AI PWA installed.</p>}
      </section>
    </div>
  );
}
