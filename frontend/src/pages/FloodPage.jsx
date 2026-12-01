import React, { useEffect, useState } from "react";
import { Waves } from "lucide-react";
import { resqApi } from "../services/api";

export default function FloodPage({ selectedZone }) {
  const [rasters, setRasters] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [tileSize, setTileSize] = useState(512);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    resqApi.listUploads().then((list) => {
      const tifs = list.filter((f) => f.file_type === "geotiff");
      setRasters(tifs);
      if (tifs.length) setSelectedId(String(tifs[0].id));
    });
  }, []);

  const runFlood = async () => {
    if (!selectedId) return;
    setBusy(true);
    setError("");
    try {
      const res = await resqApi.floodAnalysis({
        uploaded_file_id: Number(selectedId),
        zone_name: selectedZone || null,
        tile_size: Number(tileSize),
      });
      setResult(res);
    } catch (err) {
      setError(err?.response?.data?.detail || "Flood analysis request failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-white">Satellite Flood Segmentation (Prithvi-EO 2.0)</h1>
        <p className="text-xs sm:text-sm text-slate-400">
          Validates GeoTIFF bands, CRS, and spatial resolution, running tiled segmentation when Prithvi-EO 2.0 weights are installed.
        </p>
      </div>

      <div className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
        <div className="sm:col-span-2">
          <label htmlFor="flood-file" className="block text-xs text-slate-300 mb-1">
            Uploaded GeoTIFF Raster
          </label>
          <select
            id="flood-file"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full bg-[#091526] border border-slate-700 rounded-lg px-3 py-2 text-sm text-white min-h-[44px]"
          >
            <option value="">Select GeoTIFF upload...</option>
            {rasters.map((r) => (
              <option key={r.id} value={r.id}>
                #{r.id} — {r.filename}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          onClick={runFlood}
          disabled={busy || !selectedId}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-semibold min-h-[44px]"
        >
          <Waves className="w-4 h-4" />
          {busy ? "Analyzing..." : "Run Flood Analysis"}
        </button>
      </div>

      {error && <div role="alert" className="p-3 rounded-lg bg-red-950/60 border border-red-500/40 text-red-200 text-xs">{error}</div>}

      {result && (
        <div className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 space-y-3 text-xs sm:text-sm">
          <div className="flex items-center justify-between">
            <strong className="text-white">Status: {result.status}</strong>
            <span className="text-slate-400">CRS: {result.crs || "Unknown"}</span>
          </div>
          <p className="text-amber-300">{result.message}</p>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-2 border-t border-slate-800">
            <div>Flooded Pixels: <strong>{result.flooded_pixel_count}</strong></div>
            <div>Area (km²): <strong>{result.estimated_area_sqkm ?? "N/A"}</strong></div>
            <div>Resolution (m): <strong>{result.spatial_resolution_m ?? "N/A"}</strong></div>
          </div>
          {result.mask_url && (
            <img src={result.mask_url} alt="Flood segmentation mask" className="w-full max-h-80 object-contain rounded-lg" />
          )}
        </div>
      )}
    </div>
  );
}
