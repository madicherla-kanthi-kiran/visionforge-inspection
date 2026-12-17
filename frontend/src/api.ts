import type {
  AdminStats,
  BatchEvaluateResponse,
  BatchInspectResponse,
  BBox,
  CompareEntry,
  HistoryRun,
  InspectionResponse,
  SampleResponse,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.detail || `Request failed (${resp.status})`);
  }
  return data as T;
}

export const api = {
  generateSample: (surface_type: string, defect_type: string, seed: number) =>
    request<SampleResponse>("/api/samples/generate", {
      method: "POST",
      body: JSON.stringify({ surface_type, defect_type, seed, width: 320, height: 240 }),
    }),

  inspectSample: (
    image_base64: string,
    detector: string,
    threshold: number,
    surface_type: string,
    defect_label: string,
    ground_truth_boxes: BBox[]
  ) =>
    request<InspectionResponse>("/api/inspect", {
      method: "POST",
      body: JSON.stringify({
        image_base64,
        detector,
        threshold,
        surface_type,
        defect_label,
        ground_truth_boxes,
      }),
    }),

  inspectUpload: (file: File, detector: string, threshold: number) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("detector", detector);
    fd.append("threshold", String(threshold));
    return request<InspectionResponse>("/api/inspect/upload", { method: "POST", body: fd });
  },

  compareDetectors: (
    image_base64: string,
    threshold: number,
    surface_type: string,
    ground_truth_boxes: BBox[]
  ) =>
    request<{ width: number; height: number; results: CompareEntry[] }>("/api/compare", {
      method: "POST",
      body: JSON.stringify({ image_base64, threshold, surface_type, ground_truth_boxes }),
    }),

  evaluateBatch: (surface_type: string, detector: string, sample_count = 12) =>
    request<BatchEvaluateResponse>("/api/metrics/evaluate", {
      method: "POST",
      body: JSON.stringify({ surface_type, detector, sample_count, seed_start: 100 }),
    }),

  getHistory: (detector?: string) =>
    request<HistoryRun[]>(`/api/history${detector ? `?detector=${encodeURIComponent(detector)}` : ""}`),

  runBatchInspect: (surface_type: string, detector: string, threshold: number, sample_count = 8) =>
    request<BatchInspectResponse>("/api/inspect/batch", {
      method: "POST",
      body: JSON.stringify({ surface_type, detector, threshold, sample_count, seed_start: 200 }),
    }),

  getAdminStats: () => request<AdminStats>("/api/admin/stats"),
};
