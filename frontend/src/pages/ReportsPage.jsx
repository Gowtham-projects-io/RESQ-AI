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
        <h1 className="text-xl font-bold text-[#263238]">Reports & Geographical Exports</h1>
        <p className="text-xs sm:text-sm text-[#546E7A]">
          Export validated NavIC-georeferenced GeoJSON, structured detection CSVs, and assessment summaries.
        </p>
      </div>

      {fromCache && (
        <div role="status" className="p-3 rounded-xl bg-[#E9B44C]/20 border border-[#E9B44C]/60 text-[#6E4B0A] text-xs font-medium">
          Showing previously cached non-sensitive assessment summary (offline/backend unreachable).
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <a
          href={resqApi.exportGeojsonUrl(selectedZone)}
          download="resq_ai_report.geojson"
          className="flex items-center justify-center gap-2 p-4 rounded-2xl bg-[#FFFFFF] border border-[#245B57]/35 hover:bg-[#B8D8CC]/30 text-[#245B57] text-sm font-semibold min-h-[52px] shadow-sm transition-colors"
        >
          <Download className="w-4 h-4" />
          Download GeoJSON (NavIC-Georeferenced)
        </a>

        <a
          href={resqApi.exportCsvUrl(selectedZone)}
          download="resq_ai_detections.csv"
          className="flex items-center justify-center gap-2 p-4 rounded-2xl bg-[#FFFFFF] border border-[#245B57]/35 hover:bg-[#B8D8CC]/30 text-[#245B57] text-sm font-semibold min-h-[52px] shadow-sm transition-colors"
        >
          <Download className="w-4 h-4" />
          Download Detections CSV
        </a>
      </div>

      {report && (
        <section className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 sm:p-5 space-y-3 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#263238] flex items-center gap-2">
              <FileText className="w-4 h-4 text-[#245B57]" /> Disaster Assessment Summary
            </h2>
            <span className="text-xs text-[#546E7A]">{report.generated_at}</span>
          </div>
          <pre className="text-xs text-[#263238] bg-[#F7F9F7] border border-[#DFE6E2] p-3 rounded-xl overflow-x-auto">
            {JSON.stringify(report.summary, null, 2)}
          </pre>
        </section>
      )}
    </div>
  );
}
