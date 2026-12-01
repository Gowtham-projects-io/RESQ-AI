import React, { useState } from "react";
import { Camera, CheckCircle2, FileUp, RefreshCw, AlertCircle } from "lucide-react";
import { resqApi } from "../services/api";
import { useUploadRetryQueue } from "../hooks/useUploadRetryQueue";

export default function UploadPage({ zones, selectedZone }) {
  const [file, setFile] = useState(null);
  const [zone, setZone] = useState(selectedZone || "");
  const [isDemo, setIsDemo] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadedRecord, setUploadedRecord] = useState(null);
  const [error, setError] = useState("");
  const { failedJobs, addFailedJob, clearQueue } = useUploadRetryQueue();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select an image, MP4 video, GeoTIFF, JSON, or CSV file.");
      return;
    }
    setUploading(true);
    setProgress(0);
    setError("");
    setUploadedRecord(null);
    try {
      const rec = await resqApi.uploadFile(file, zone || selectedZone || null, isDemo, setProgress);
      setUploadedRecord(rec);
    } catch (err) {
      const msg = err?.response?.data?.detail || "Upload failed due to network or validation error.";
      setError(msg);
      addFailedJob({ filename: file.name, zone, error: msg });
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-white">Disaster Data Upload</h1>
        <p className="text-xs sm:text-sm text-slate-400">
          Upload UAV images (JPG/PNG), UAV videos (MP4), satellite GeoTIFFs, or NavIC/camera metadata (JSON/CSV).
        </p>
      </div>

      <form onSubmit={handleSubmit} className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-4 sm:p-6 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="upload-zone" className="block text-xs font-medium text-slate-300 mb-1.5">
              Chennai CMA Study Zone
            </label>
            <select
              id="upload-zone"
              value={zone}
              onChange={(e) => setZone(e.target.value)}
              className="w-full bg-[#091526] border border-slate-700 rounded-lg px-3 py-2 text-sm text-white min-h-[44px]"
            >
              <option value="">All CMA / Unspecified</option>
              {zones.map((z) => (
                <option key={z.zone_name} value={z.zone_name}>
                  {z.zone_name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end">
            <label className="flex items-center gap-2.5 p-2.5 rounded-lg bg-[#091526] border border-slate-700 w-full min-h-[44px] cursor-pointer text-xs sm:text-sm">
              <input
                type="checkbox"
                checked={isDemo}
                onChange={(e) => setIsDemo(e.target.checked)}
                className="accent-cyan-400 w-4 h-4"
              />
              <span>Label as Historical Demonstration Sample</span>
            </label>
          </div>
        </div>

        {/* Standard File Picker */}
        <div>
          <label htmlFor="disaster-file" className="block text-xs font-medium text-slate-300 mb-1.5">
            Select File (JPG, JPEG, PNG, MP4, GeoTIFF, JSON, CSV)
          </label>
          <input
            id="disaster-file"
            type="file"
            accept=".jpg,.jpeg,.png,.mp4,.tif,.tiff,.geotiff,.json,.csv"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="block w-full text-xs sm:text-sm text-slate-300 file:mr-3 file:py-2.5 file:px-4 file:rounded-lg file:border-0 file:bg-cyan-600 file:text-white file:font-semibold hover:file:bg-cyan-500 bg-[#091526] border border-slate-700 rounded-lg p-1.5"
          />
        </div>

        {/* Mobile Camera Capture (where supported by browser) */}
        <div className="flex flex-wrap items-center gap-3">
          <label className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-[#091526] border border-slate-700 hover:border-cyan-500 text-xs sm:text-sm text-cyan-300 font-medium cursor-pointer min-h-[44px]">
            <Camera className="w-4 h-4" aria-hidden="true" />
            <span>Capture Image (Mobile Camera)</span>
            <input
              type="file"
              accept="image/*"
              capture="environment"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="sr-only"
            />
          </label>
          <span className="text-[11px] text-slate-400">
            Camera capture availability depends on mobile browser permissions; desktop falls back to file picker.
          </span>
        </div>

        {file && (
          <div className="p-3 rounded-lg bg-[#091526] border border-slate-800 text-xs text-slate-300">
            Selected: <strong className="text-white">{file.name}</strong> ({(file.size / 1024).toFixed(1)} KB)
          </div>
        )}

        {uploading && (
          <div className="space-y-1">
            <div className="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
              <div className="bg-cyan-400 h-2.5 transition-all" style={{ width: `${progress}%` }} />
            </div>
            <p className="text-xs text-cyan-300">Uploading... {progress}%</p>
          </div>
        )}

        <button
          type="submit"
          disabled={uploading}
          className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-60 text-white text-sm font-semibold min-h-[44px]"
        >
          <FileUp className="w-4 h-4" aria-hidden="true" />
          {uploading ? "Uploading..." : "Upload to RESQ-AI Backend"}
        </button>
      </form>

      {error && (
        <div role="alert" className="p-3 rounded-lg bg-red-950/60 border border-red-500/40 text-red-200 text-xs sm:text-sm flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {uploadedRecord && (
        <div role="status" className="p-4 rounded-xl bg-emerald-950/40 border border-emerald-500/40 text-emerald-200 text-xs sm:text-sm space-y-1">
          <div className="flex items-center gap-2 font-semibold">
            <CheckCircle2 className="w-4 h-4" />
            File uploaded (ID #{uploadedRecord.id}) — Ready for AI Inference
          </div>
          <p className="text-emerald-300/90">
            Type: {uploadedRecord.file_type} • Zone: {uploadedRecord.geographical_area || "Unspecified"} • Note: File has NOT been analysed yet; open Object Detection, Flood Analysis, or Building Damage to run inference.
          </p>
        </div>
      )}

      {failedJobs.length > 0 && (
        <section className="bg-[#0c1a2e] border border-amber-500/30 rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-xs sm:text-sm font-semibold text-amber-300 flex items-center gap-2">
              <RefreshCw className="w-4 h-4" /> Failed Upload Log (Re-select file to retry)
            </h2>
            <button type="button" onClick={clearQueue} className="text-xs text-slate-400 hover:text-white">
              Clear
            </button>
          </div>
          {failedJobs.map((j) => (
            <div key={j.id} className="text-xs text-slate-300 flex justify-between gap-2 border-t border-slate-800 pt-2">
              <span className="truncate">{j.filename}</span>
              <span className="text-amber-400 shrink-0">{j.error}</span>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}
