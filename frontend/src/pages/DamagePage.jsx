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
        <h1 className="text-xl font-bold text-[#263238]">xView2-Compatible Building Damage Assessment</h1>
        <p className="text-xs sm:text-sm text-[#546E7A]">
          Compares pre-disaster and post-disaster imagery across 4 damage categories (no-damage, minor, major, destroyed).
        </p>
      </div>

      <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
        <div>
          <label htmlFor="pre-img" className="block text-xs font-semibold text-[#263238] mb-1">
            Pre-Disaster Image (Optional)
          </label>
          <select
            id="pre-img"
            value={preId}
            onChange={(e) => setPreId(e.target.value)}
            className="w-full bg-[#F7F9F7] border border-[#DFE6E2] rounded-xl px-3 py-2 text-sm text-[#263238] min-h-[44px]"
          >
            <option value="">None</option>
            {images.map((i) => (
              <option key={i.id} value={i.id}>#{i.id} — {i.filename}</option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="post-img" className="block text-xs font-semibold text-[#263238] mb-1">
            Post-Disaster Image
          </label>
          <select
            id="post-img"
            value={postId}
            onChange={(e) => setPostId(e.target.value)}
            className="w-full bg-[#F7F9F7] border border-[#DFE6E2] rounded-xl px-3 py-2 text-sm text-[#263238] min-h-[44px]"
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
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#245B57] hover:bg-[#1B4643] disabled:opacity-50 text-white text-sm font-semibold min-h-[44px]"
        >
          <Building2 className="w-4 h-4" />
          {busy ? "Assessing..." : "Assess Damage"}
        </button>
      </div>

      {error && <div role="alert" className="p-3.5 rounded-xl bg-[#E76F51]/15 border border-[#E76F51]/50 text-[#9E351B] text-xs font-medium">{error}</div>}

      {result && (
        <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm space-y-3 text-xs sm:text-sm">
          <div className="font-semibold text-[#6E4B0A] whitespace-pre-line">{result.message}</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 border-t border-[#DFE6E2]">
            {Object.entries(result.summary || {}).map(([k, v]) => (
              <div key={k} className="p-2.5 rounded-xl bg-[#F7F9F7] border border-[#DFE6E2]">
                <div className="text-[11px] text-[#546E7A]">{k}</div>
                <div className="text-lg font-bold text-[#263238]">{v}</div>
              </div>
            ))}
          </div>
          {result.annotated_url && (
            <img src={result.annotated_url} alt="Building damage assessment overlay" className="w-full max-h-80 object-contain rounded-xl" />
          )}
        </div>
      )}
    </div>
  );
}
