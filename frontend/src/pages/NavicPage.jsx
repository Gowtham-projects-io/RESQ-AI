import React, { useState } from "react";
import { Compass, PlugZap, ShieldCheck, XCircle } from "lucide-react";
import { resqApi } from "../services/api";

const HISTORICAL_NAVIC_SAMPLE = JSON.stringify(
  {
    receiver_id: "navic-demo-log-velachery",
    constellation_source: "NAVIC",
    latitude: 12.9792,
    longitude: 80.2185,
    altitude: 85.0,
    timestamp: "2025-12-04T08:15:00Z",
    positioning_status: "valid",
    satellites_used: 6,
    receiver_accuracy: 3.2,
  },
  null,
  2
);

const REJECTED_GPS_SAMPLE = "$GPGGA,101500.00,1304.9620,N,08016.2420,E,1,08,0.9,50.0,M,0.0,M,,*6D";

export default function NavicPage({ navicStatus, onRefreshNavic }) {
  const [serialPort, setSerialPort] = useState("");
  const [baudRate, setBaudRate] = useState(9600);
  const [payload, setPayload] = useState(HISTORICAL_NAVIC_SAMPLE);
  const [fmt, setFmt] = useState("auto");
  const [isHistorical, setIsHistorical] = useState(true);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const handleConnect = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await resqApi.navicConnect({ input_mode: "serial", serial_port: serialPort, baud_rate: Number(baudRate) });
      if (onRefreshNavic) await onRefreshNavic();
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitPayload = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await resqApi.navicData({
        payload,
        format: fmt,
        is_historical_sample: isHistorical,
      });
      setResult(res);
      if (onRefreshNavic) await onRefreshNavic();
    } catch (err) {
      setResult({ error: err?.response?.data?.detail || "Validation error" });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-white">NavIC-Only Positioning & Validation</h1>
        <p className="text-xs sm:text-sm text-slate-400">
          Exclusive ISRO NavIC positioning. GPS, GLONASS, Galileo, BeiDou, QZSS, multi-constellation, and browser geolocation are strictly prohibited.
        </p>
      </div>

      {/* Hardware Status Banner */}
      <div
        role="status"
        className={`p-4 rounded-xl border ${
          navicStatus?.connected
            ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-200"
            : "bg-amber-950/40 border-amber-500/40 text-amber-200"
        }`}
      >
        <div className="font-bold text-sm flex items-center gap-2">
          <Compass className="w-4 h-4" />
          {navicStatus?.status_banner || "NAVIC RECEIVER NOT CONNECTED"}
        </div>
        <p className="text-xs mt-1">
          {navicStatus?.message || "Live positioning unavailable. Connect a compatible NavIC receiver."}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <form onSubmit={handleConnect} className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-3">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <PlugZap className="w-4 h-4 text-cyan-400" /> Serial NavIC Receiver Connection
          </h2>
          <div>
            <label htmlFor="serial-port" className="block text-xs text-slate-300 mb-1">
              Serial Port (e.g., COM3 or /dev/ttyUSB0)
            </label>
            <input
              id="serial-port"
              type="text"
              value={serialPort}
              onChange={(e) => setSerialPort(e.target.value)}
              placeholder="COM3"
              className="w-full bg-[#091526] border border-slate-700 rounded-lg px-3 py-2 text-sm text-white min-h-[42px]"
            />
          </div>
          <div>
            <label htmlFor="baud-rate" className="block text-xs text-slate-300 mb-1">
              Baud Rate
            </label>
            <input
              id="baud-rate"
              type="number"
              value={baudRate}
              onChange={(e) => setBaudRate(e.target.value)}
              className="w-full bg-[#091526] border border-slate-700 rounded-lg px-3 py-2 text-sm text-white min-h-[42px]"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="px-4 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-semibold min-h-[44px]"
          >
            Connect NavIC Receiver
          </button>
        </form>

        <form onSubmit={handleSubmitPayload} className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-white">NavIC Log / NMEA / RINEX Validator</h2>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => { setPayload(HISTORICAL_NAVIC_SAMPLE); setIsHistorical(true); }}
                className="text-[11px] px-2 py-1 rounded bg-slate-800 text-cyan-300"
              >
                Load NavIC Demo
              </button>
              <button
                type="button"
                onClick={() => { setPayload(REJECTED_GPS_SAMPLE); setIsHistorical(false); }}
                className="text-[11px] px-2 py-1 rounded bg-slate-800 text-red-300"
              >
                Test GPS Rejection
              </button>
            </div>
          </div>

          <textarea
            rows={5}
            value={payload}
            onChange={(e) => setPayload(e.target.value)}
            aria-label="NavIC receiver payload"
            className="w-full bg-[#091526] border border-slate-700 rounded-lg p-2.5 text-xs font-mono text-slate-100"
          />

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <select
              value={fmt}
              onChange={(e) => setFmt(e.target.value)}
              aria-label="Payload format"
              className="bg-[#091526] border border-slate-700 rounded-lg px-2.5 py-1.5 text-white min-h-[38px]"
            >
              <option value="auto">Auto-detect</option>
              <option value="nmea">NMEA 0183</option>
              <option value="json">JSON</option>
              <option value="csv">CSV</option>
              <option value="rinex">RINEX</option>
            </select>

            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={isHistorical}
                onChange={(e) => setIsHistorical(e.target.checked)}
                className="accent-cyan-400"
              />
              <span>Historical demonstration log (not live)</span>
            </label>
          </div>

          <button
            type="submit"
            disabled={busy}
            className="px-4 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-semibold min-h-[44px]"
          >
            Validate & Store Observation
          </button>
        </form>
      </div>

      {result && (
        <div className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-2 text-xs">
          {result.error ? (
            <div className="text-red-300">{result.error}</div>
          ) : (
            <>
              <div className="font-semibold text-white">
                Accepted: {result.accepted_count} • Rejected: {result.rejected_count} • System: {result.positioning_system}
              </div>
              {result.observations?.map((o) => (
                <div key={o.id} className="p-2.5 rounded bg-[#091526] border border-slate-800 flex items-start gap-2">
                  {o.validation_status === "rejected" || o.validation_status === "stale" || o.validation_status === "unverified" ? (
                    <XCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
                  ) : (
                    <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  )}
                  <div>
                    <div className="font-semibold text-white">
                      {o.validation_status} — Constellation: {o.constellation_source}
                    </div>
                    {o.rejection_reason ? (
                      <div className="text-red-300">{o.rejection_reason}</div>
                    ) : (
                      <div className="text-slate-300">
                        Lat: {o.latitude}, Lon: {o.longitude}, Alt: {o.altitude}m, Sats: {o.satellites_used}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </>
          )}
        </div>
      )}
    </div>
  );
}
