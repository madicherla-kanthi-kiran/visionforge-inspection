# Architecture — VisionForge Inspection Platform

- **`backend/app/vision/generator.py`**: Synthesizes realistic surface textures and injects defects with exact bounding-box ground truth.
- **`backend/app/vision/detectors.py`**: Implements `sobel_edge`, `otsu_adaptive`, and `local_contrast` in pure NumPy + sparse 8-connected BFS region extraction + proximity box merging + normalized anomaly heatmap encoding.
- **`backend/app/vision/metrics.py`**: Computes bounding-box IoU matching, F1, Confusion Matrix, and trapezoidal ROC AUC curves across sensitivity thresholds.
- **`frontend/src/components/`**: Interactive HTML5 `<canvas>` bounding-box & ground-truth overlay (`BBoxCanvas.tsx`), SVG `RocChart.tsx`, and `ConfusionMatrix.tsx`.
