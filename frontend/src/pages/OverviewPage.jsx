import React, { useEffect, useState } from "react";
import { Activity, AlertTriangle, Car, Compass, Cpu, Play, Users, Waves } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { MetricCard } from "../components/MetricCard";
import { ModelStatusBadge } from "../components/StatusBadges";
import { ResponsiveGrid } from "../responsive/ResponsiveGrid";
import { resqApi } from "../services/api";

export default function OverviewPage({ selectedZone, navicStatus, onRefreshGlobal }) {
  const [report, setReport] = useState(null);
  const [models, setModels] = useState(null);
  const [demoBusy, setDemoBusy] = useState(false);
  const [demoMsg, setDemoMsg] = useState("");
  const [error, setError] = useState("");

  const loadData = async () => {
    try {
      setError("");
      const [rep, mod] = await Promise.all([resqApi.assessmentReport(), resqApi.modelsStatus()]);
      setReport(rep);
      setModels(mod);
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to reach backend summary endpoint.");
    }
  };

  useEffect(() => {
    loadData();
  }, [selectedZone]);

  const handleDemoStage = async () => {
    setDemoBusy(true);
    setDemoMsg("");
    try {
      const res = await resqApi.prepareDemoSample(selectedZone || "South Chennai");
      setDemoMsg(
        `Staged DEMO file #${res.uploaded_file_id} + historical NavIC log #${res.navic_observation_id} (${res.zone_name}). Open Object Detection to run YOLO11n.`
      );
      await loadData();
      if (onRefreshGlobal) onRefreshGlobal();
    } catch (err) {
      setDemoMsg(err?.response?.data?.detail || "Demo preparation failed.");
    } finally {
      setDemoBusy(false);
    }
  };

  const s = report?.summary || {};
  const chartData = [
    { name: "People", count: s.people_detected || 0 },
    { name: "Vehicles", count: s.vehicles_detected || 0 },
    { name: "Georef", count: s.georeferenced_detections || 0 },
    { name: "Flood Runs", count: s.flood_runs || 0 },
    { name: "Damage", count: s.damage_records || 0 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-[#263238]">RESQ-AI Command Overview</h1>
          <p className="text-xs sm:text-sm text-[#546E7A]">
            Expanded Chennai Metropolitan Area (~5,904 km²) • Scope: {selectedZone || "All CMA Zones"}
          </p>
        </div>
        <button
          type="button"
          onClick={handleDemoStage}
          disabled={demoBusy}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#245B57] hover:bg-[#1B4643] disabled:opacity-60 text-white text-sm font-semibold min-h-[44px] shadow-sm transition-colors"
        >
          <Play className="w-4 h-4" aria-hidden="true" />
          {demoBusy ? "Staging Demo..." : "Load Historical Demo Sample"}
        </button>
      </div>

      {demoMsg && (
        <div role="status" className="p-3.5 rounded-xl bg-[#B8D8CC]/35 border border-[#245B57]/30 text-[#245B57] text-xs sm:text-sm font-medium">
          {demoMsg}
        </div>
      )}

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-[#E76F51]/15 border border-[#E76F51]/50 text-[#9E351B] text-xs sm:text-sm font-medium">
          {error}
        </div>
      )}

      <ResponsiveGrid cols={4}>
        <MetricCard
          label="People Detected"
          value={s.people_detected ?? 0}
          subtitle="Visual detections only (not confirmed victims)"
          icon={Users}
          accent="teal"
        />
        <MetricCard
          label="Vehicles Detected"
          value={s.vehicles_detected ?? 0}
          subtitle="Cars, buses, trucks, motorcycles, boats"
          icon={Car}
          accent="teal"
        />
        <MetricCard
          label="High-Priority Zones"
          value={s.high_priority_locations ?? 0}
          subtitle="From executed 5-agent assessments"
          icon={AlertTriangle}
          accent="red"
        />
        <MetricCard
          label="NavIC Receiver"
          value={navicStatus?.connected ? "LIVE" : "DISCONNECTED"}
          subtitle="NAVIC_ONLY policy (no GPS fallback)"
          icon={Compass}
          accent={navicStatus?.connected ? "green" : "amber"}
        />
      </ResponsiveGrid>

      <ResponsiveGrid cols={2}>
        <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-[#263238] flex items-center gap-2">
              <Activity className="w-4 h-4 text-[#245B57]" aria-hidden="true" />
              Processed Records Breakdown
            </h2>
            <span className="text-xs text-[#546E7A]">SQLite Live Counts</span>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#DFE6E2" />
                <XAxis dataKey="name" stroke="#546E7A" fontSize={12} />
                <YAxis stroke="#546E7A" fontSize={12} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", borderColor: "#DFE6E2", color: "#263238", borderRadius: "10px" }} />
                <Bar dataKey="count" fill="#245B57" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#263238] flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[#245B57]" aria-hidden="true" />
              Model Availability & Memory
            </h2>
            <span className="text-xs text-[#546E7A]">
              Free RAM: {models?.ram_available_gb ?? "—"} / {models?.ram_total_gb ?? "—"} GB
            </span>
          </div>
          <div className="space-y-2">
            {(models?.models || []).map((m) => (
              <div key={m.key} className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-[#F7F9F7] border border-[#DFE6E2]">
                <div className="min-w-0">
                  <div className="text-xs sm:text-sm font-medium text-[#263238] truncate">{m.name}</div>
                  <div className="text-[11px] text-[#546E7A] truncate">{m.checkpoint_path || "Not configured"}</div>
                </div>
                <ModelStatusBadge status={m.status} />
              </div>
            ))}
          </div>
        </section>
      </ResponsiveGrid>

      <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 shadow-sm">
        <h2 className="text-sm font-semibold text-[#263238] mb-3 flex items-center gap-2">
          <Waves className="w-4 h-4 text-[#245B57]" aria-hidden="true" />
          Latest Processing Activity
        </h2>
        {!report?.recent_uploads?.length ? (
          <p className="text-xs sm:text-sm text-[#546E7A]">
            No processed disaster files recorded yet. Upload imagery or load the labeled historical demo sample.
          </p>
        ) : (
          <div className="space-y-2">
            {report.recent_uploads.map((u) => (
              <div key={u.id} className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-xl bg-[#F7F9F7] border border-[#DFE6E2] text-xs">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="font-semibold text-[#263238] truncate">{u.filename}</span>
                  {Boolean(u.is_demo) && (
                    <span className="px-2 py-0.5 rounded-full bg-[#E9B44C]/25 text-[#6E4B0A] border border-[#E9B44C]/60 text-[10px] font-semibold">
                      DEMO
                    </span>
                  )}
                </div>
                <div className="text-[#546E7A] flex items-center gap-3">
                  <span>{u.file_type}</span>
                  <span>{u.geographical_area || "CMA"}</span>
                  <span className="text-[#245B57] font-semibold">{u.processing_status}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
