import React, { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import { resqApi } from "../services/api";

const CACHED_REPORT_KEY = "resq_ai_cached_assessment";

export default function ReportsPage({ selectedZone }) {
  const [report, setReport] = useState(() => {
    try {
      const saved = localStorage.getItem(CACHED_REPORT_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [fromCache, setFromCache] = useState(false);

  useEffect(() => {
    resqApi
      .assessmentReport()
      .then((data) => {
        setReport(data);
        setFromCache(false);
        try {
          localStorage.setItem(CACHED_REPORT_KEY, JSON.stringify(data));
        } catch {
          // ignore storage limits
        }
      })
      .catch(() => {
        if (report) setFromCache(true);
      });
  }, []);

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-white">Reports & Geographical Exports</h1>
        <p className="text-xs sm:text-sm text-slate-400">
          Export validated NavIC-georeferenced GeoJSON, structured detection CSVs, and assessment summaries.
        </p>
      </div>

      {fromCache && (
        <div role="status" className="p-3 rounded-lg bg-amber-950/50 border border-amber-500/40 text-amber-200 text-xs">
          Showing previously cached non-sensitive assessment summary (offline/backend unreachable).
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <a
          href={resqApi.exportGeojsonUrl(selectedZone)}
          download="resq_ai_report.geojson"
          className="flex items-center justify-center gap-2 p-4 rounded-xl bg-[#0c1a2e] border border-cyan-500/40 hover:bg-cyan-950/30 text-cyan-300 text-sm font-semibold min-h-[52px]"
        >
          <Download className="w-4 h-4" />
          Download GeoJSON (NavIC-Georeferenced)
        </a>

        <a
          href={resqApi.exportCsvUrl(selectedZone)}
          download="resq_ai_detections.csv"
          className="flex items-center justify-center gap-2 p-4 rounded-xl bg-[#0c1a2e] border border-cyan-500/40 hover:bg-cyan-950/30 text-cyan-300 text-sm font-semibold min-h-[52px]"
        >
          <Download className="w-4 h-4" />
          Download Detections CSV
        </a>
      </div>

      {report && (
        <section className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <FileText className="w-4 h-4 text-cyan-400" /> Disaster Assessment Summary
            </h2>
            <span className="text-xs text-slate-400">{report.generated_at}</span>
          </div>
          <pre className="text-xs text-slate-300 bg-[#091526] p-3 rounded-lg overflow-x-auto">
            {JSON.stringify(report.summary, null, 2)}
          </pre>
        </section>
      )}
    </div>
  );
}
