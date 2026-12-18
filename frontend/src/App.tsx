import React, { useEffect, useState } from "react";
import { api } from "./api";
import { BBoxCanvas } from "./components/BBoxCanvas";
import { ConfusionMatrix } from "./components/ConfusionMatrix";
import { RocChart } from "./components/RocChart";
import type {
  AdminStats,
  BatchEvaluateResponse,
  BatchInspectResponse,
  CompareEntry,
  HistoryRun,
  InspectionResponse,
  SampleResponse,
} from "./types";

type TabId = "inspect" | "compare" | "metrics" | "history";

export function App() {
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    try {
      return localStorage.getItem("visionforge_theme") === "light" ? "light" : "dark";
    } catch {
      return "dark";
    }
  });
  const [tab, setTab] = useState<TabId>("inspect");
  const [surface, setSurface] = useState("pcb");
  const [defect, setDefect] = useState("scratch");
  const [seed, setSeed] = useState(42);
  const [detector, setDetector] = useState("sobel_edge");
  const [threshold, setThreshold] = useState(0.55);
  const [showGt, setShowGt] = useState(true);

  const [sample, setSample] = useState<SampleResponse | null>(null);
  const [result, setResult] = useState<InspectionResponse | null>(null);
  const [compareResults, setCompareResults] = useState<CompareEntry[]>([]);
  const [batchEval, setBatchEval] = useState<BatchEvaluateResponse | null>(null);
  const [batchRun, setBatchRun] = useState<BatchInspectResponse | null>(null);
  const [history, setHistory] = useState<HistoryRun[]>([]);
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("visionforge_theme", theme);
    } catch {
      // Ignore storage failures
    }
  }, [theme]);

  useEffect(() => {
    void loadSampleAndInspect("pcb", "scratch", 42, "sobel_edge", 0.55);
  }, []);

  async function refreshHistory() {
    const [runs, st] = await Promise.all([api.getHistory(), api.getAdminStats()]);
    setHistory(runs);
    setStats(st);
  }

  async function loadSampleAndInspect(
    s: string,
    d: string,
    seedVal: number,
    det: string,
    thr: number
  ) {
    setError(null);
    setBusy(true);
    try {
      const gen = await api.generateSample(s, d, seedVal);
      setSample(gen);
      const insp = await api.inspectSample(
        gen.image_base64,
        det,
        thr,
        gen.surface_type,
        gen.defect_type,
        gen.ground_truth_boxes
      );
      setResult(insp);
      await refreshHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Inspection failed");
    } finally {
      setBusy(false);
    }
  }

  async function runCompare() {
    if (!sample) return;
    setError(null);
    setBusy(true);
    try {
      const res = await api.compareDetectors(
        sample.image_base64,
        threshold,
        sample.surface_type,
        sample.ground_truth_boxes
      );
      setCompareResults(res.results);
      setTab("compare");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setBusy(false);
    }
  }

  async function runBatchMetrics() {
    setError(null);
    setBusy(true);
    try {
      const ev = await api.evaluateBatch(surface, detector, 12);
      setBatchEval(ev);
      setTab("metrics");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setBusy(true);
    try {
      const res = await api.inspectUpload(file, detector, threshold);
      const dataUrl = await new Promise<string>((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result));
        reader.readAsDataURL(file);
      });
      setSample({
        surface_type: "custom_upload",
        defect_type: "uploaded",
        seed: 0,
        width: res.width,
        height: res.height,
        image_base64: dataUrl,
        ground_truth_boxes: [],
      });
      setResult(res);
      await refreshHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  }

  return (
    <div>
      <header className="topbar">
        <div className="row-gap">
          <span className="badge">VISIONFORGE CV</span>
          {(["inspect", "compare", "metrics", "history"] as TabId[]).map((id) => (
            <button
              key={id}
              type="button"
              className={`tab-btn ${tab === id ? "active" : ""}`}
              onClick={() => setTab(id)}
            >
              {id === "inspect"
                ? "Inspect & Annotate"
                : id === "compare"
                ? "Compare Detectors"
                : id === "metrics"
                ? "ROC & Confusion"
                : `History (${history.length})`}
            </button>
          ))}
        </div>
        <div className="row-gap">
          <a className="btn" href="/api/export/csv" download>
            Export CSV
          </a>
          <a className="btn" href="/api/export/json" download>
            Export JSON
          </a>
          <button
            type="button"
            className="btn"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
          >
            {theme === "dark" ? "Light Theme" : "Dark Theme"}
          </button>
        </div>
      </header>

      <main className="main-content">
        {error && <div className="error-banner">{error}</div>}

        <section className="panel" style={{ marginBottom: 18 }}>
          <div className="row-gap">
            <label>
              Surface:{" "}
              <select className="select" value={surface} onChange={(e) => setSurface(e.target.value)}>
                <option value="pcb">PCB Copper</option>
                <option value="metal_plate">Brushed Metal</option>
                <option value="wafer">Silicon Wafer</option>
              </select>
            </label>
            <label>
              Sample Defect:{" "}
              <select className="select" value={defect} onChange={(e) => setDefect(e.target.value)}>
                <option value="scratch">Scratch</option>
                <option value="pit">Corrosion Pit</option>
                <option value="bridge">Solder Bridge</option>
                <option value="mixed">Mixed (2 defects)</option>
                <option value="clean">Clean Baseline</option>
              </select>
            </label>
            <label>
              Detector:{" "}
              <select className="select" value={detector} onChange={(e) => setDetector(e.target.value)}>
                <option value="ensemble">Ensemble Consensus (3-Way NMS)</option>
                <option value="sobel_edge">Sobel Gradient</option>
                <option value="otsu_adaptive">Otsu Adaptive</option>
                <option value="local_contrast">Local Contrast MAD</option>
              </select>
            </label>
            <label>
              Sensitivity ({threshold.toFixed(2)}):{" "}
              <input
                type="range"
                min="0.20"
                max="0.90"
                step="0.05"
                value={threshold}
                onChange={(e) => setThreshold(Number(e.target.value))}
              />
            </label>
            <button
              type="button"
              className="btn primary"
              disabled={busy}
              onClick={() => loadSampleAndInspect(surface, defect, seed, detector, threshold)}
            >
              Generate & Inspect
            </button>
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => {
                const nextSeed = seed + 1;
                setSeed(nextSeed);
                void loadSampleAndInspect(surface, defect, nextSeed, detector, threshold);
              }}
            >
              New Seed ({seed})
            </button>
            <button type="button" className="btn" disabled={busy || !sample} onClick={runCompare}>
              Compare All 4
            </button>
            <button type="button" className="btn" disabled={busy} onClick={runBatchMetrics}>
              Run 12-Sample ROC Eval
            </button>
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={async () => {
                setError(null);
                setBusy(true);
                try {
                  const res = await api.runBatchInspect(surface, detector, threshold, 8);
                  setBatchRun(res);
                  await refreshHistory();
                  setTab("history");
                } catch (err) {
                  setError(err instanceof Error ? err.message : "Batch run failed");
                } finally {
                  setBusy(false);
                }
              }}
            >
              Run 8-Frame Batch QC
            </button>
            <label className="btn">
              Upload PNG/JPG
              <input type="file" accept="image/*" style={{ display: "none" }} onChange={handleUpload} />
            </label>
          </div>
        </section>

        {tab === "inspect" && sample && result && (
          <div className="grid-2">
            <section className="panel">
              <div className="row-gap" style={{ justifyContent: "space-between", marginBottom: 10 }}>
                <h3>Canvas Detection Overlay (Run #{result.run_id})</h3>
                <label className="muted">
                  <input type="checkbox" checked={showGt} onChange={(e) => setShowGt(e.target.checked)} /> Show
                  Ground Truth (dashed green)
                </label>
              </div>
              <BBoxCanvas
                imageSrc={sample.image_base64}
                width={sample.width}
                height={sample.height}
                predictions={result.detections}
                groundTruth={sample.ground_truth_boxes}
                showGroundTruth={showGt}
              />
              <div style={{ marginTop: 14 }}>
                <div className="muted" style={{ marginBottom: 6 }}>
                  Normalized Anomaly Heatmap ({result.detector})
                </div>
                <img
                  src={result.heatmap_preview_base64}
                  alt="Detector anomaly heatmap"
                  style={{ width: 220, borderRadius: 8, border: "1px solid var(--border)" }}
                />
              </div>
            </section>

            <section className="panel">
              <div className="row-gap" style={{ justifyContent: "space-between" }}>
                <h3>Inspection Verdict</h3>
                <span className={`badge ${result.passed_qc ? "pass" : "fail"}`}>
                  {result.passed_qc ? "PASS QC (0 defects)" : `FAIL QC (${result.detected_count} defects)`}
                </span>
              </div>
              <div className="kpi-grid" style={{ marginTop: 12 }}>
                <div className="kpi-card">
                  <div className="kpi-label">Latency</div>
                  <div className="kpi-value">{result.latency_ms} ms</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">F1 Score</div>
                  <div className="kpi-value">
                    {result.metrics ? result.metrics.f1_score.toFixed(2) : "N/A"}
                  </div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Mean IoU</div>
                  <div className="kpi-value">
                    {result.metrics ? result.metrics.mean_iou.toFixed(2) : "N/A"}
                  </div>
                </div>
              </div>
              <h4>Detected Bounding Boxes ({result.detections.length})</h4>
              <table className="table">
                <thead>
                  <tr>
                    <th>Label</th>
                    <th>Coords (x, y, w, h)</th>
                    <th>Score</th>
                  </tr>
                </thead>
                <tbody>
                  {result.detections.map((b, idx) => (
                    <tr key={idx}>
                      <td>{b.label}</td>
                      <td>
                        ({b.x}, {b.y}, {b.w}, {b.h})
                      </td>
                      <td>{(b.score * 100).toFixed(1)}%</td>
                    </tr>
                  ))}
                  {result.detections.length === 0 && (
                    <tr>
                      <td colSpan={3} className="muted">
                        No defects above threshold.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </section>
          </div>
        )}

        {tab === "compare" && (
          <div className="grid-3">
            {compareResults.map((entry) => (
              <section key={entry.detector} className="panel">
                <div className="row-gap" style={{ justifyContent: "space-between" }}>
                  <h3>{entry.detector}</h3>
                  <span className={`badge ${entry.passed_qc ? "pass" : "fail"}`}>
                    {entry.detected_count} box(es)
                  </span>
                </div>
                <p className="muted">Runtime: {entry.latency_ms} ms</p>
                {entry.metrics && (
                  <p>
                    Precision: <strong>{entry.metrics.precision}</strong> · Recall:{" "}
                    <strong>{entry.metrics.recall}</strong> · F1: <strong>{entry.metrics.f1_score}</strong>
                  </p>
                )}
              </section>
            ))}
          </div>
        )}

        {tab === "metrics" && batchEval && (
          <div className="grid-2">
            <section className="panel">
              <h3>
                ROC Evaluation ({batchEval.detector} on {batchEval.surface_type})
              </h3>
              <RocChart curve={batchEval.roc_curve} auc={batchEval.roc_auc} />
              <p className="muted">
                Optimal Threshold: <strong>{batchEval.best_threshold}</strong> · Best Image-Level F1:{" "}
                <strong>{batchEval.best_f1}</strong> ({batchEval.sample_count} samples)
              </p>
            </section>
            <section className="panel">
              <h3>Optimal Confusion Matrix</h3>
              <ConfusionMatrix cm={batchEval.confusion_matrix} />
            </section>
          </div>
        )}

        {tab === "history" && (
          <section className="panel">
            {batchRun && (
              <div className="kpi-grid" style={{ marginBottom: 14 }}>
                <div className="kpi-card">
                  <div className="kpi-label">Batch Throughput</div>
                  <div className="kpi-value">{batchRun.throughput_fps} FPS</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Batch Mean F1</div>
                  <div className="kpi-value">{batchRun.avg_f1_score.toFixed(2)}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">QC Pass / Total</div>
                  <div className="kpi-value">
                    {batchRun.passed_qc_count}/{batchRun.sample_count}
                  </div>
                </div>
              </div>
            )}
            {stats && (
              <div className="kpi-grid">
                <div className="kpi-card">
                  <div className="kpi-label">Total Runs</div>
                  <div className="kpi-value">{stats.total_runs}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">QC Pass Rate</div>
                  <div className="kpi-value">{stats.pass_rate_pct}%</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Avg F1</div>
                  <div className="kpi-value">{stats.avg_f1_score ?? "—"}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Avg Latency</div>
                  <div className="kpi-value">{stats.avg_latency_ms} ms</div>
                </div>
              </div>
            )}
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Surface</th>
                  <th>Defect</th>
                  <th>Detector</th>
                  <th>Verdict</th>
                  <th>F1</th>
                  <th>Latency</th>
                </tr>
              </thead>
              <tbody>
                {history.map((r) => (
                  <tr key={r.id}>
                    <td>#{r.id}</td>
                    <td>{r.surface_type}</td>
                    <td>{r.defect_label}</td>
                    <td>{r.detector}</td>
                    <td>{r.passed_qc ? "PASS" : `FAIL (${r.detected_count})`}</td>
                    <td>{r.f1_score !== null ? r.f1_score.toFixed(2) : "—"}</td>
                    <td>{r.latency_ms} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
      </main>
    </div>
  );
}
export default App;
