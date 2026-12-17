export interface BBox {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  score: number;
}

export interface EvalMetrics {
  tp: number;
  fp: number;
  fn: number;
  precision: number;
  recall: number;
  f1_score: number;
  mean_iou: number;
}

export interface SampleResponse {
  surface_type: string;
  defect_type: string;
  seed: number;
  width: number;
  height: number;
  image_base64: string;
  ground_truth_boxes: BBox[];
}

export interface InspectionResponse {
  run_id: number;
  detector: string;
  threshold: number;
  surface_type: string;
  defect_label: string;
  width: number;
  height: number;
  detected_count: number;
  passed_qc: boolean;
  latency_ms: number;
  detections: BBox[];
  metrics: EvalMetrics | null;
  heatmap_preview_base64: string;
}

export interface CompareEntry {
  detector: string;
  detected_count: number;
  passed_qc: boolean;
  latency_ms: number;
  detections: BBox[];
  metrics: EvalMetrics | null;
}

export interface RocPoint {
  threshold: number;
  fpr: number;
  tpr: number;
  precision: number;
  recall: number;
  f1_score: number;
}

export interface BatchEvaluateResponse {
  detector: string;
  surface_type: string;
  sample_count: number;
  roc_auc: number;
  best_threshold: number;
  best_f1: number;
  confusion_matrix: { tp: number; fp: number; fn: number; tn: number };
  roc_curve: RocPoint[];
}

export interface HistoryRun {
  id: number;
  surface_type: string;
  defect_label: string;
  detector: string;
  threshold: number;
  detected_count: number;
  passed_qc: boolean;
  f1_score: number | null;
  mean_iou: number | null;
  latency_ms: number;
  created_at: string;
}

export interface AdminStats {
  total_runs: number;
  passed_qc: number;
  failed_qc: number;
  pass_rate_pct: number;
  avg_f1_score: number | null;
  avg_latency_ms: number;
  by_detector: Record<string, number>;
}

export interface BatchInspectItem {
  seed: number;
  defect_type: string;
  passed_qc: boolean;
  detected_count: number;
  f1_score: number;
  latency_ms: number;
}

export interface BatchInspectResponse {
  surface_type: string;
  detector: string;
  sample_count: number;
  passed_qc_count: number;
  avg_f1_score: number;
  throughput_fps: number;
  items: BatchInspectItem[];
}
