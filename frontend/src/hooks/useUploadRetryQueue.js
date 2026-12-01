import { useState } from "react";

const QUEUE_KEY = "resq_ai_retry_queue";

export function useUploadRetryQueue() {
  const [failedJobs, setFailedJobs] = useState(() => {
    try {
      const raw = localStorage.getItem(QUEUE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });

  const addFailedJob = (meta) => {
    // Store only non-sensitive metadata (filename, size, zone, error) — never secrets/raw payloads
    const next = [
      { id: Date.now(), filename: meta.filename, zone: meta.zone || "Unspecified", error: meta.error, ts: new Date().toISOString() },
      ...failedJobs,
    ].slice(0, 10);
    setFailedJobs(next);
    try {
      localStorage.setItem(QUEUE_KEY, JSON.stringify(next));
    } catch {
      // ignore storage quota errors
    }
  };

  const clearQueue = () => {
    setFailedJobs([]);
    try {
      localStorage.removeItem(QUEUE_KEY);
    } catch {
      // ignore
    }
  };

  return { failedJobs, addFailedJob, clearQueue };
}
