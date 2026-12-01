import React, { useState } from "react";
import { Download, Server, ShieldCheck } from "lucide-react";
import { usePwaInstall } from "../hooks/usePwaInstall";
import { getApiBaseUrl, setApiBaseUrl } from "../services/api";

export default function SettingsPage({ health }) {
  const { canInstall, installed, promptInstall } = usePwaInstall();
  const [apiUrl, setApiUrl] = useState(getApiBaseUrl());
  const [savedMsg, setSavedMsg] = useState("");

  const handleSaveBackend = (e) => {
    e.preventDefault();
    setApiBaseUrl(apiUrl);
    setSavedMsg("Backend API URL updated. Reloading connection...");
    setTimeout(() => window.location.reload(), 400);
  };

  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-[#263238]">System Settings & PWA Information</h1>
        <p className="text-xs sm:text-sm text-[#546E7A]">
          Backend connection, positioning policy, and Progressive Web App installation state.
        </p>
      </div>

      <form onSubmit={handleSaveBackend} className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 space-y-3 text-xs sm:text-sm shadow-sm">
        <h2 className="font-semibold text-[#263238] flex items-center gap-2">
          <Server className="w-4 h-4 text-[#245B57]" /> FastAPI Backend Endpoint
        </h2>
        <p className="text-xs text-[#546E7A]">
          Leave blank when using local Vite dev proxy (`http://127.0.0.1:5173`). When opening from GitHub Pages, point this to a running RESQ-AI FastAPI backend URL (e.g., `http://127.0.0.1:8000` or your HTTPS backend).
        </p>
        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="url"
            value={apiUrl}
            onChange={(e) => setApiUrl(e.target.value)}
            placeholder="http://127.0.0.1:8000"
            aria-label="FastAPI backend base URL"
            className="flex-1 bg-[#F7F9F7] border border-[#DFE6E2] rounded-xl px-3 py-2 text-sm text-[#263238] min-h-[42px]"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-[#245B57] hover:bg-[#1B4643] text-white font-semibold min-h-[42px]"
          >
            Save & Reconnect
          </button>
        </div>
        {savedMsg && <div className="text-xs text-[#43866A] font-medium">{savedMsg}</div>}
      </form>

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
