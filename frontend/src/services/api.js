import axios from "axios";

const API_STORAGE_KEY = "resq_ai_api_base";

export function getApiBaseUrl() {
  try {
    const saved = localStorage.getItem(API_STORAGE_KEY);
    if (saved) return saved.replace(/\/+$/, "");
  } catch {
    // ignore storage access issues
  }
  return (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");
}

export function setApiBaseUrl(url) {
  const clean = String(url || "").trim().replace(/\/+$/, "");
  try {
    if (clean) localStorage.setItem(API_STORAGE_KEY, clean);
    else localStorage.removeItem(API_STORAGE_KEY);
  } catch {
    // ignore
  }
  apiClient.defaults.baseURL = clean;
}

export const apiClient = axios.create({
  baseURL: getApiBaseUrl(),
  timeout: 120000,
});

// Safe retry helper for transient network drops on idempotent requests
export async function withRetry(fn, retries = 2, delayMs = 800) {
  let lastErr;
  for (let i = 0; i <= retries; i += 1) {
    try {
      return await fn();
    } catch (err) {
      lastErr = err;
      if (i < retries && (!err.response || err.response.status >= 500)) {
        await new Promise((r) => setTimeout(r, delayMs * (i + 1)));
        continue;
      }
      throw err;
    }
  }
  throw lastErr;
}

export const resqApi = {
  health: () => withRetry(() => apiClient.get("/api/health").then((r) => r.data)),
  modelsStatus: () => withRetry(() => apiClient.get("/api/models/status").then((r) => r.data)),
  cmaBoundary: () => withRetry(() => apiClient.get("/api/cma/boundary").then((r) => r.data)),
  cmaZones: () => withRetry(() => apiClient.get("/api/cma/zones").then((r) => r.data)),
  listUploads: () => withRetry(() => apiClient.get("/api/uploads").then((r) => r.data)),
  listDetections: (params = {}) => withRetry(() => apiClient.get("/api/detections", { params }).then((r) => r.data)),
  mapData: (zone) => withRetry(() => apiClient.get("/api/map-data", { params: zone ? { zone } : {} }).then((r) => r.data)),
  assessmentReport: () => withRetry(() => apiClient.get("/api/reports/assessment").then((r) => r.data)),

  uploadFile: (file, geographicalArea, isDemo = false, onProgress) => {
    const form = new FormData();
    form.append("file", file);
    if (geographicalArea) form.append("geographical_area", geographicalArea);
    form.append("is_demo", String(isDemo));
    return apiClient
      .post("/api/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      })
      .then((r) => r.data);
  },

  detectImage: (payload) => apiClient.post("/api/detect", payload).then((r) => r.data),
  processVideo: (payload) => apiClient.post("/api/process-video", payload).then((r) => r.data),
  floodAnalysis: (payload) => apiClient.post("/api/flood-analysis", payload).then((r) => r.data),
  damageAnalysis: (payload) => apiClient.post("/api/damage-analysis", payload).then((r) => r.data),
  georeference: (payload) => apiClient.post("/api/georeference", payload).then((r) => r.data),

  navicStatus: () => withRetry(() => apiClient.get("/api/navic/status").then((r) => r.data)),
  navicConnect: (payload) => apiClient.post("/api/navic/connect", payload).then((r) => r.data),
  navicData: (payload) => apiClient.post("/api/navic/data", payload).then((r) => r.data),

  agentsAnalyse: (payload) => apiClient.post("/api/agents/analyse", payload).then((r) => r.data),
  prepareDemoSample: (zoneName) =>
    apiClient.post("/api/demo/prepare-sample", null, { params: { zone_name: zoneName } }).then((r) => r.data),
  evaluateModel: (payload) => apiClient.post("/api/evaluate", payload).then((r) => r.data),

  exportGeojsonUrl: (zone) => `${getApiBaseUrl()}/api/reports/geojson${zone ? `?zone=${encodeURIComponent(zone)}` : ""}`,
  exportCsvUrl: (zone) => `${getApiBaseUrl()}/api/reports/csv${zone ? `?zone=${encodeURIComponent(zone)}` : ""}`,
};
