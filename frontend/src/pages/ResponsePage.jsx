import React, { useEffect, useState } from "react";
import { AlertTriangle, ShieldAlert } from "lucide-react";
import { PriorityBadge } from "../components/StatusBadges";
import { resqApi } from "../services/api";

export default function ResponsePage({ selectedZone, latestAnalysis }) {
  const [analysis, setAnalysis] = useState(latestAnalysis || null);
  const [mapData, setMapData] = useState(null);

  useEffect(() => {
    resqApi.mapData(selectedZone).then(setMapData).catch(() => {});
    if (!analysis) {
      resqApi.agentsAnalyse({ zone_name: selectedZone || null, use_llm: false }).then(setAnalysis).catch(() => {});
    }
  }, [selectedZone]);

  const hospitals = mapData?.osm_reference?.hospitals?.slice(0, 5) || [];
  const shelters = mapData?.osm_reference?.shelters?.slice(0, 5) || [];

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-[#263238]">Emergency Response Decision Support</h1>
        <p className="text-xs sm:text-sm text-[#546E7A]">
          Explainable priority weights: People (30%), Flood (25%), Building Damage (20%), Road Access (15%), Facility Proximity (10%).
        </p>
      </div>

      <div role="note" className="p-3.5 rounded-2xl bg-[#E9B44C]/20 border border-[#E9B44C]/60 text-[#6E4B0A] text-xs flex items-start gap-2 font-medium">
        <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-[#8F6008]" />
        <span>
          {analysis?.disclaimer ||
            "AI DECISION-SUPPORT SUGGESTION ONLY — Not an official emergency instruction. Verify road passability and facility availability independently."}
        </span>
      </div>

      {analysis && (
        <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-xs text-[#546E7A]">Zone: {analysis.zone_name || "Chennai CMA"} • Updated {analysis.timestamp}</div>
              <div className="text-2xl font-bold text-[#263238]">Priority Score: {analysis.priority_score} / 100</div>
            </div>
            <PriorityBadge level={analysis.priority_level} />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
            {Object.entries(analysis.factor_scores || {}).map(([k, f]) => (
              <div key={k} className="p-3 rounded-xl bg-[#F7F9F7] border border-[#DFE6E2] text-xs">
                <div className="text-[#546E7A] capitalize">{k.replaceAll("_", " ")}</div>
                <div className="text-lg font-bold text-[#245B57] mt-0.5">{f.score}</div>
                <div className="text-[11px] text-[#546E7A]">Weight: {Math.round(f.weight * 100)}%</div>
              </div>
            ))}
          </div>

          <div className="space-y-2">
            <h2 className="text-sm font-semibold text-[#263238] flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-[#245B57]" /> Recommended Support Actions
            </h2>
            <ul className="list-disc pl-5 space-y-1 text-xs sm:text-sm text-[#263238]">
              {(analysis.recommendations || []).map((rec, i) => (
                <li key={i}>{rec}</li>
              ))}
            </ul>
          </div>

          {analysis.missing_evidence?.length > 0 && (
            <div className="p-3 rounded-xl bg-[#E9B44C]/15 border border-[#E9B44C]/50 text-xs text-[#6E4B0A]">
              <strong>Missing Evidence:</strong> {analysis.missing_evidence.join(" • ")}
            </div>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 space-y-2 shadow-sm">
          <h2 className="text-sm font-semibold text-[#263238]">Reference Hospitals (OSM — Availability Unverified)</h2>
          {hospitals.map((h) => (
            <div key={h.osm_id} className="text-xs p-2.5 rounded-xl bg-[#F7F9F7] border border-[#DFE6E2] flex justify-between gap-2">
              <span className="text-[#263238] font-medium truncate">{h.name}</span>
              <span className="text-[#546E7A] shrink-0">{h.latitude}, {h.longitude}</span>
            </div>
          ))}
        </section>

        <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 space-y-2 shadow-sm">
          <h2 className="text-sm font-semibold text-[#263238]">Reference Shelters (OSM — Readiness Unverified)</h2>
          {shelters.length === 0 ? (
            <p className="text-xs text-[#546E7A]">No OSM shelter POIs tagged in this filtered bounding box.</p>
          ) : (
            shelters.map((s) => (
              <div key={s.osm_id} className="text-xs p-2.5 rounded-xl bg-[#F7F9F7] border border-[#DFE6E2] flex justify-between gap-2">
                <span className="text-[#263238] font-medium truncate">{s.name}</span>
                <span className="text-[#546E7A] shrink-0">{s.latitude}, {s.longitude}</span>
              </div>
            ))
          )}
        </section>
      </div>
    </div>
  );
}
