import React, { useEffect, useState } from "react";
import { Building2 } from "lucide-react";
import { resqApi } from "../services/api";

export default function DamagePage({ selectedZone }) {
  const [images, setImages] = useState([]);
  const [preId, setPreId] = useState("");
  const [postId, setPostId] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    resqApi.listUploads().then((list) => {
      const imgs = list.filter((f) => f.file_type === "image" || f.file_type === "geotiff");
      setImages(imgs);
      if (imgs.length) setPostId(String(imgs[0].id));
    });
  }, []);

  const runDamage = async () => {
    if (!postId) return;
    setBusy(true);
    setError("");
    try {
      const res = await resqApi.damageAnalysis({
        pre_disaster_file_id: preId ? Number(preId) : null,
        post_disaster_file_id: Number(postId),
        zone_name: selectedZone || null,
      });
      setResult(res);
    } catch (err) {
      setError(err?.response?.data?.detail || "Building damage assessment failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-white">xView2-Compatible Building Damage Assessment</h1>
        <p className="text-xs sm:text-sm text-slate-400">
          Compares pre-disaster and post-disaster imagery across 4 damage categories (no-damage, minor, major, destroyed).
        </p>
      </div>

      <div className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
        <div>
          <label htmlFor="pre-img" className="block text-xs text-slate-300 mb-1">
            Pre-Disaster Image (Optional)
          </label>
          <select
            id="pre-img"
            value={preId}
            onChange={(e) => setPreId(e.target.value)}
            className="w-full bg-[#091526] border border-slate-700 rounded-lg px-3 py-2 text-sm text-white min-h-[44px]"
          >
            <option value="">None</option>
            {images.map((i) => (
              <option key={i.id} value={i.id}>#{i.id} — {i.filename}</option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="post-img" className="block text-xs text-slate-300 mb-1">
            Post-Disaster Image
          </label>
          <select
            id="post-img"
            value={postId}
            onChange={(e) => setPostId(e.target.value)}
            className="w-full bg-[#091526] border border-slate-700 rounded-lg px-3 py-2 text-sm text-white min-h-[44px]"
          >
            <option value="">Select image...</option>
            {images.map((i) => (
              <option key={i.id} value={i.id}>#{i.id} — {i.filename}</option>
            ))}
          </select>
        </div>

        <button
          type="button"
          onClick={runDamage}
          disabled={busy || !postId}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-semibold min-h-[44px]"
        >
          <Building2 className="w-4 h-4" />
          {busy ? "Assessing..." : "Assess Damage"}
        </button>
      </div>

      {error && <div role="alert" className="p-3 rounded-lg bg-red-950/60 border border-red-500/40 text-red-200 text-xs">{error}</div>}

      {result && (
        <div className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-3 text-xs sm:text-sm">
          <div className="font-semibold text-amber-300 whitespace-pre-line">{result.message}</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 border-t border-slate-800">
            {Object.entries(result.summary || {}).map(([k, v]) => (
              <div key={k} className="p-2 rounded bg-[#091526] border border-slate-800">
                <div className="text-[11px] text-slate-400">{k}</div>
                <div className="text-lg font-bold text-white">{v}</div>
              </div>
            ))}
          </div>
          {result.annotated_url && (
            <img src={result.annotated_url} alt="Building damage assessment overlay" className="w-full max-h-80 object-contain rounded-lg" />
          )}
        </div>
      )}
    </div>
  );
}
