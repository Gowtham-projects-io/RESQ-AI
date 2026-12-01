import React from "react";
import { Download, ShieldCheck } from "lucide-react";
import { usePwaInstall } from "../hooks/usePwaInstall";

export default function SettingsPage({ health }) {
  const { canInstall, installed, promptInstall } = usePwaInstall();

  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-white">System Settings & PWA Information</h1>
        <p className="text-xs sm:text-sm text-slate-400">
          Security, positioning policy, and Progressive Web App installation state.
        </p>
      </div>

      <section className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-2 text-xs sm:text-sm">
        <h2 className="font-semibold text-white flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-cyan-400" /> Positioning & Security Policy
        </h2>
        <div className="text-slate-300">Positioning System: <strong>{health?.positioning_system || "NAVIC_ONLY"}</strong></div>
        <div className="text-slate-300">GPS Enabled: <strong>{String(health?.gps_enabled ?? false)}</strong></div>
        <div className="text-slate-300">Multi-Constellation Enabled: <strong>{String(health?.multi_constellation_enabled ?? false)}</strong></div>
        <div className="text-slate-400 text-xs pt-1">
          API secrets stay exclusively on the FastAPI backend. Browser geolocation is never invoked.
        </div>
      </section>

      <section className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-3 text-xs sm:text-sm">
        <h2 className="font-semibold text-white">PWA Installation</h2>
        <p className="text-slate-400">
          RESQ-AI can be installed on supported desktop, Android, and iOS/iPadOS browsers. Note that PWA standalone installation capabilities vary by OS and browser and are not identical to native OS binaries on all devices.
        </p>
        {canInstall && (
          <button
            type="button"
            onClick={promptInstall}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-semibold min-h-[44px]"
          >
            <Download className="w-4 h-4" /> Install RESQ-AI PWA
          </button>
        )}
        {installed && <p className="text-emerald-300">RESQ-AI PWA installed.</p>}
      </section>
    </div>
  );
}
