import React, { useState } from "react";
import { Bot, Play } from "lucide-react";
import { PriorityBadge } from "../components/StatusBadges";
import { resqApi } from "../services/api";

export default function AgentsPage({ selectedZone, onLatestAnalysis }) {
  const [useLlm, setUseLlm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState("");

  const runWorkflow = async () => {
    setBusy(true);
    setError("");
    try {
      const res = await resqApi.agentsAnalyse({
        zone_name: selectedZone || null,
        use_llm: useLlm,
      });
      setAnalysis(res);
      if (onLatestAnalysis) onLatestAnalysis(res);
    } catch (err) {
      setError(err?.response?.data?.detail || "Agent workflow failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5 max-w-4xl">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#263238]">Five-Agent LangGraph Decision Workflow</h1>
          <p className="text-xs sm:text-sm text-[#546E7A]">
            Coordinates Vision → Damage Assessment → Geospatial → Priority Assessment → Emergency Response with deterministic fallback.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-xs text-[#263238] cursor-pointer">
            <input type="checkbox" checked={useLlm} onChange={(e) => setUseLlm(e.target.checked)} className="accent-[#245B57]" />
            <span>Optional Groq Synthesis</span>
          </label>
          <button
            type="button"
            onClick={runWorkflow}
            disabled={busy}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#245B57] hover:bg-[#1B4643] disabled:opacity-60 text-white text-sm font-semibold min-h-[44px] shadow-sm"
          >
            <Play className="w-4 h-4" />
            {busy ? "Executing Agents..." : "Run 5-Agent Analysis"}
          </button>
        </div>
      </div>

      {error && <div role="alert" className="p-3.5 rounded-xl bg-[#E76F51]/15 border border-[#E76F51]/50 text-[#9E351B] text-xs font-medium">{error}</div>}

      {analysis && (
        <div className="space-y-4">
          <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs text-[#546E7A]">Overall Priority Score ({analysis.mode})</div>
              <div className="text-2xl font-bold text-[#263238]">{analysis.priority_score} / 100</div>
            </div>
            <PriorityBadge level={analysis.priority_level} />
          </div>

          <div className="space-y-3">
            {analysis.agents.map((ag, idx) => (
              <article key={ag.agent} className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 space-y-2 shadow-sm">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="text-sm font-semibold text-[#245B57] flex items-center gap-2">
                    <Bot className="w-4 h-4" />
                    {idx + 1}. {ag.agent}
                  </h2>
                  <span className="text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-[#B8D8CC]/45 text-[#245B57]">
                    {ag.status}
                  </span>
                </div>
                <div className="text-xs text-[#455A64]"><strong className="text-[#263238]">Input Evidence:</strong> {ag.input_evidence}</div>
                <div className="text-xs text-[#263238]"><strong>Result:</strong> {ag.result}</div>
                <div className="text-xs text-[#546E7A]"><strong>Uncertainty:</strong> {ag.uncertainty}</div>
                {ag.missing_information?.length > 0 && (
                  <div className="text-xs text-[#6E4B0A] bg-[#E9B44C]/15 px-3 py-2 rounded-xl border border-[#E9B44C]/45">
                    <strong>Missing Information:</strong> {ag.missing_information.join(" | ")}
                  </div>
                )}
              </article>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
