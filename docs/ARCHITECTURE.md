# Architecture — VisionForge Industrial CV Platform

```mermaid
flowchart LR
    IN[Upload / Synthetic Surface] --> VER[PIL Verify + 640px Guard]
    VER --> DET[Sobel · Otsu · MAD · Ensemble NMS]
    DET --> BFS[8-Connected Sparse BFS + Box Merge]
    BFS --> EVAL[Greedy IoU + F1 + Confusion Matrix + ROC AUC]
    DET --> HM[Normalized Anomaly Heatmap PNG]
    EVAL & HM --> DB[(SQLAlchemy WAL Audit DB)]
    DB --> EXP[Sanitized CSV / JSON Export]
```

## Components
1. **`backend/app/vision/generator.py`**: Reproducible synthetic PCB copper, brushed metal, and silicon wafer texture + ground-truth defect generator.
2. **`backend/app/vision/detectors.py`**: Four pure-NumPy AOI modes (`sobel_edge`, `otsu_adaptive`, `local_contrast`, and multi-detector `ensemble` consensus fusion).
3. **`backend/app/vision/metrics.py`**: IoU box matcher, confusion matrix, and trapezoidal ROC AUC evaluation.
4. **`frontend/src/components/`**: Interactive HTML5 `<canvas>` overlay (`BBoxCanvas.tsx`), SVG `RocChart.tsx`, and `ConfusionMatrix.tsx`.
