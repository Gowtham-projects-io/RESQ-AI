import React, { useEffect, useState } from "react";
import { Compass, Film, ScanSearch } from "lucide-react";
import { ResponsiveTable } from "../responsive/ResponsiveGrid";
import { resqApi } from "../services/api";

export default function DetectPage() {
  const [uploads, setUploads] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [conf, setConf] = useState(0.25);
  const [frameSkip, setFrameSkip] = useState(5);
  const [tracking, setTracking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [geoResult, setGeoResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    resqApi.listUploads().then((list) => {
      const media = list.filter((f) => f.file_type === "image" || f.file_type === "video");
      setUploads(media);
      if (media.length && !selectedId) setSelectedId(String(media[0].id));
    });
  }, []);

  const selectedFile = uploads.find((u) => String(u.id) === String(selectedId));

  const runInference = async () => {
    if (!selectedFile) return;
    setBusy(true);
    setError("");
    setResult(null);
    setGeoResult(null);
    try {
      if (selectedFile.file_type === "video") {
        const res = await resqApi.processVideo({
          uploaded_file_id: selectedFile.id,
          frame_skip: Number(frameSkip),
          confidence: Number(conf),
          enable_tracking: tracking,
        });
        setResult({ kind: "video", data: res });
      } else {
        const res = await resqApi.detectImage({
          uploaded_file_id: selectedFile.id,
          confidence: Number(conf),
        });
        setResult({ kind: "image", data: res });
      }
    } catch (err) {
      setError(err?.response?.data?.detail || "YOLO11n inference failed.");
    } finally {
      setBusy(false);
    }
  };

  const runGeoref = async () => {
    if (!selectedFile) return;
    setBusy(true);
    setError("");
    try {
      const res = await resqApi.georeference({
        uploaded_file_id: selectedFile.id,
        camera_metadata: {
          focal_length_px: 1000,
          image_width: 1280,
          image_height: 720,
          roll_deg: 0,
          pitch_deg: -90,
          yaw_deg: 0,
        },
        terrain_elevation_m: 10,
      });
      setGeoResult(res);
    } catch (err) {
      setError(err?.response?.data?.detail || "Georeferencing failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-[#263238]">YOLO11n Object Detection & Video Inference</h1>
        <p className="text-xs sm:text-sm text-[#546E7A]">
          Runs Ultralytics YOLO11n on CPU via the FastAPI backend. Coordinates remain null until NavIC georeferencing runs.
        </p>
      </div>

      <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <div className="md:col-span-2">
          <label htmlFor="detect-file" className="block text-xs font-semibold text-[#263238] mb-1">
            Uploaded Image / Video
          </label>
          <select
            id="detect-file"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full bg-[#F7F9F7] border border-[#DFE6E2] rounded-xl px-3 py-2 text-sm text-[#263238] min-h-[44px]"
          >
            <option value="">Select uploaded media...</option>
            {uploads.map((u) => (
              <option key={u.id} value={u.id}>
                #{u.id} — {u.filename} ({u.file_type})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="conf-input" className="block text-xs font-semibold text-[#263238] mb-1">
            Confidence ({conf})
          </label>
          <input
            id="conf-input"
            type="number"
            min="0.05"
            max="0.95"
            step="0.05"
            value={conf}
            onChange={(e) => setConf(e.target.value)}
            className="w-full bg-[#F7F9F7] border border-[#DFE6E2] rounded-xl px-3 py-2 text-sm text-[#263238] min-h-[44px]"
          />
        </div>

        <button
          type="button"
          onClick={runInference}
          disabled={busy || !selectedFile}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#245B57] hover:bg-[#1B4643] disabled:opacity-50 text-white text-sm font-semibold min-h-[44px] shadow-sm"
        >
          {selectedFile?.file_type === "video" ? <Film className="w-4 h-4" /> : <ScanSearch className="w-4 h-4" />}
          {busy ? "Processing..." : "Run YOLO11n"}
        </button>

        {selectedFile?.file_type === "video" && (
          <div className="md:col-span-4 flex flex-wrap gap-4 pt-2 border-t border-[#DFE6E2] text-xs text-[#263238]">
            <label className="flex items-center gap-2">
              <span>Frame Skip:</span>
              <input
                type="number"
                min="1"
                max="30"
                value={frameSkip}
                onChange={(e) => setFrameSkip(e.target.value)}
                className="w-20 bg-[#F7F9F7] border border-[#DFE6E2] rounded-lg px-2 py-1 text-[#263238]"
              />
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={tracking} onChange={(e) => setTracking(e.target.checked)} className="accent-[#245B57]" />
              <span>Enable Ultralytics Tracking (non-identifying frame IDs)</span>
            </label>
          </div>
        )}
      </div>

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-[#E76F51]/15 border border-[#E76F51]/50 text-[#9E351B] text-xs sm:text-sm font-medium">
          {error}
        </div>
      )}

      {result?.kind === "image" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm text-xs sm:text-sm text-[#263238]">
            <div>
              Model: <strong>{result.data.model_name}</strong> • Total: <strong>{result.data.total_detections}</strong> • People:{" "}
              <strong>{result.data.people_count}</strong> • Vehicles: <strong>{result.data.vehicle_count}</strong> • Time:{" "}
              {result.data.processing_time_ms} ms
            </div>
            <button
              type="button"
              onClick={runGeoref}
              disabled={busy}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[#B8D8CC]/45 hover:bg-[#B8D8CC]/70 text-[#245B57] text-xs font-semibold min-h-[40px]"
            >
              <Compass className="w-4 h-4" />
              Georeference with Latest NavIC
            </button>
          </div>

          {result.data.annotated_url && (
            <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-3 shadow-sm">
              <img
                src={result.data.annotated_url}
                alt="YOLO11n annotated detection output"
                className="w-full max-h-[480px] object-contain rounded-xl mx-auto"
              />
            </div>
          )}

          <ResponsiveTable>
            <table className="w-full text-left text-xs">
              <thead className="bg-[#F7F9F7] text-[#546E7A] uppercase border-b border-[#DFE6E2]">
                <tr>
                  <th className="p-3">Class</th>
                  <th className="p-3">Confidence</th>
                  <th className="p-3">BBox</th>
                  <th className="p-3">NavIC Coords</th>
                  <th className="p-3">Quality</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DFE6E2]">
                {result.data.detections.map((d, i) => (
                  <tr key={d.id || i}>
                    <td className="p-3 font-semibold text-[#263238]">{d.class_name}</td>
                    <td className="p-3">{(d.confidence * 100).toFixed(1)}%</td>
                    <td className="p-3 text-[#546E7A]">[{d.bbox.join(", ")}]</td>
                    <td className="p-3">{d.latitude != null ? `${d.latitude}, ${d.longitude}` : "null"}</td>
                    <td className="p-3 text-[#6E4B0A] font-medium">{d.coordinate_quality}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </ResponsiveTable>
        </div>
      )}

      {result?.kind === "video" && (
        <div className="bg-[#FFFFFF] border border-[#DFE6E2] rounded-2xl p-4 shadow-sm space-y-3 text-xs sm:text-sm">
          <div>
            Processed {result.data.frames_processed}/{result.data.frames_total} frames (skip={result.data.frame_skip}) •
            Detections: <strong>{result.data.total_detections}</strong> • {result.data.processing_time_ms} ms
          </div>
          {result.data.annotated_video_url && (
            <video src={result.data.annotated_video_url} controls className="w-full max-h-[420px] rounded-xl bg-black" />
          )}
        </div>
      )}

      {geoResult && (
        <div role="status" className="p-3.5 rounded-xl bg-[#B8D8CC]/35 border border-[#245B57]/35 text-xs sm:text-sm text-[#245B57] font-medium whitespace-pre-line">
          {geoResult.message} (Georeferenced: {geoResult.georeferenced_count})
        </div>
      )}
    </div>
  );
}
