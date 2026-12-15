# VisionForge — Industrial Computer Vision Inspection Platform

Full-stack automated optical inspection (AOI) and detector evaluation workbench built with **FastAPI**, **NumPy**, **Pillow**, **SQLAlchemy 2.x**, and **React 18 + TypeScript**.

## Key Capabilities
- **Synthetic Surface & Defect Generator**: Deterministic generator for `pcb`, `metal_plate`, and `wafer` surfaces with `clean`, `scratch`, `pit`, `bridge`, and `mixed` defects plus exact ground-truth bounding boxes.
- **3 Pure-NumPy Detectors**:
  1. `sobel_edge`: Smoothed Sobel gradient magnitude + local background/chroma residual.
  2. `otsu_adaptive`: Variance-maximizing Otsu adaptive thresholding over background-subtracted residual.
  3. `local_contrast`: Robust Median + MAD Z-score anomaly detector.
- **Quantitative CV Metrics**: Greedy IoU matching (`Precision`, `Recall`, `F1 Score`, `Mean IoU`), Confusion Matrix (`TP/FP/FN/TN`), and multi-threshold ROC Curve + trapezoidal AUC.
- **Security & Data Export**: PIL `Image.verify()` validation (`<= 5 MB`), sliding-window HTTP `429` rate limiter, strict security headers, and CSV formula-injection neutralization (`sanitize_csv_cell`).

## Local Setup
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

## Verification
```bash
cd backend && pytest -v
cd frontend && npm run build
```
