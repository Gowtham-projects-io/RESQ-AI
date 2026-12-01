import React, { useEffect, useState } from "react";
import { Waves } from "lucide-react";
import { resqApi } from "../services/api";

export default function FloodPage({ selectedZone }) {
  const [rasters, setRasters] = useState([]);
  const [selectedId, setSelectedId] = useState("");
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
        tile_size: 512,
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
        <h1 className="text-xl font-bold text-[#263238]">Satellite Flood Segmentation (Prithvi-EO 2.0)</h1>
        <p className="text-xs sm:text-sm text-[#546E7A]">
          Validates GeoTIFF bands, CRS, and spatial resolution, running tiled segmentation when Prithvi-EO 2.0 weights are installed.
        </p>
      </div>

      <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
        <div className="sm:col-span-2">
          <label htmlFor="flood-file" className="block text-xs font-semibold text-[#263238] mb-1">
            Uploaded GeoTIFF Raster
          </label>
          <select
            id="flood-file"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full bg-[#F7F9F7] border border-[#DFE6E2] rounded-xl px-3 py-2 text-sm text-[#263238] min-h-[44px]"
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
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#245B57] hover:bg-[#1B4643] disabled:opacity-50 text-white text-sm font-semibold min-h-[44px]"
        >
          <Waves className="w-4 h-4" />
          {busy ? "Analyzing..." : "Run Flood Analysis"}
        </button>
      </div>

      {error && <div role="alert" className="p-3.5 rounded-xl bg-[#E76F51]/15 border border-[#E76F51]/50 text-[#9E351B] text-xs font-medium">{error}</div>}

      {result && (
        <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm space-y-3 text-xs sm:text-sm">
          <div className="flex items-center justify-between">
            <strong className="text-[#263238]">Status: {result.status}</strong>
            <span className="text-[#546E7A]">CRS: {result.crs || "Unknown"}</span>
          </div>
          <p className="text-[#6E4B0A] font-medium">{result.message}</p>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-2 border-t border-[#DFE6E2]">
            <div>Flooded Pixels: <strong>{result.flooded_pixel_count}</strong></div>
            <div>Area (km²): <strong>{result.estimated_area_sqkm ?? "N/A"}</strong></div>
            <div>Resolution (m): <strong>{result.spatial_resolution_m ?? "N/A"}</strong></div>
          </div>
          {result.mask_url && (
            <img src={result.mask_url} alt="Flood segmentation mask" className="w-full max-h-80 object-contain rounded-xl" />
          )}
        </div>
      )}
    </div>
  );
}
