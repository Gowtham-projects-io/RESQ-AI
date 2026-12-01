import React, { useEffect, useState } from "react";
import { Cpu, RefreshCw } from "lucide-react";
import { ModelStatusBadge } from "../components/StatusBadges";
import { resqApi } from "../services/api";

export default function ModelsPage() {
  const [data, setData] = useState(null);
  const [evalRes, setEvalRes] = useState(null);

  const refresh = () => resqApi.modelsStatus().then(setData).catch(() => {});

  useEffect(() => {
    refresh();
  }, []);

  const runSampleEval = async () => {
    const res = await resqApi.evaluateModel({
      task: "damage",
      y_true: ["no-damage", "minor-damage", "major-damage", "destroyed"],
      y_pred: ["no-damage", "minor-damage", "major-damage", "destroyed"],
    });
    setEvalRes(res);
  };

  return (
    <div className="space-y-5 max-w-4xl">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-white">Model Management & RAM Budget</h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Lazy-loading single-model residency designed for 8 GB RAM CPU environments.
          </p>
        </div>
        <button
          type="button"
          onClick={refresh}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-[#0c1a2e] border border-slate-700 text-xs text-cyan-300 min-h-[40px]"
        >
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {data && (
        <div className="p-3 rounded-xl bg-[#0c1a2e] border border-slate-800 text-xs sm:text-sm flex flex-wrap gap-4">
          <span>Active Loaded Model: <strong className="text-cyan-300">{data.active_model || "None"}</strong></span>
          <span>RAM Available: <strong>{data.ram_available_gb} GB</strong> / {data.ram_total_gb} GB</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {(data?.models || []).map((m) => (
          <div key={m.key} className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <div className="font-semibold text-sm text-white flex items-center gap-2">
                <Cpu className="w-4 h-4 text-cyan-400" /> {m.name}
              </div>
              <ModelStatusBadge status={m.status} />
            </div>
            <div className="text-xs text-slate-400 break-all">Path: {m.checkpoint_path || "N/A"}</div>
            {m.last_error && <div className="text-xs text-amber-300">{m.last_error}</div>}
          </div>
        ))}
      </div>

      <section className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Evaluation Module Verification</h2>
          <button
            type="button"
            onClick={runSampleEval}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-cyan-300 min-h-[36px]"
          >
            Test Metrics Calculator
          </button>
        </div>
        {evalRes && (
          <pre className="text-xs text-slate-300 bg-[#091526] p-3 rounded-lg overflow-x-auto">
            {JSON.stringify(evalRes, null, 2)}
          </pre>
        )}
      </section>
    </div>
  );
}
