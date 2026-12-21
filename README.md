# VisionForge — Industrial Computer Vision Inspection Platform

<p>
  <a href="https://github.com/madicherla-kanthi-kiran/visionforge-inspection/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/madicherla-kanthi-kiran/visionforge-inspection/ci.yml?branch=main&style=flat-square&logo=github" alt="CI Status"></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/NumPy-Pure%20CV-013243?style=flat-square&logo=numpy&logoColor=white" alt="NumPy CV">
  <img src="https://img.shields.io/badge/React-18%20TypeScript-3178C6?style=flat-square&logo=react&logoColor=white" alt="React TS">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="License MIT">
</p>

Automated optical inspection (AOI) and quantitative computer-vision benchmark workbench built with **FastAPI**, **NumPy**, **Pillow**, **SQLAlchemy 2.x**, and **React 18 + TypeScript**.

## Key Capabilities
- **Synthetic Surface & Defect Generator**: Deterministic `pcb`, `metal_plate`, and `wafer` textures with `clean`, `scratch`, `pit`, `bridge`, and `mixed` ground-truth boxes.
- **4 Pure-NumPy Inspection Modes**: `sobel_edge`, `otsu_adaptive`, `local_contrast` (MAD Z-score), plus multi-detector **IoU consensus `ensemble` fusion** and sparse 8-connected BFS box localization.
- **Batch QC & Quantitative Metrics**: Multi-frame batch audit (`POST /api/inspect/batch`), Precision/Recall/F1, Mean IoU, Confusion Matrix, and trapezoidal ROC AUC evaluation.
- **Security & Safe Export**: PIL `Image.verify()` validation (`<= 5 MB`), `640px` resize guard, sliding-window HTTP `429` limiter, strict CSP headers, and CSV formula-injection neutralization.

## Architecture & Docs
- [Architecture Overview & Mermaid Pipeline](docs/ARCHITECTURE.md)
- [ADR-001: Deterministic Pure-NumPy AOI & Ensemble Consensus](docs/adr/001-deterministic-aoi-detectors.md)
- [Security Policy](SECURITY.md)

## Architecture

```mermaid
flowchart LR
    Gen[Synthetic defect generator] --> Img[Surface image]
    Upload[Uploaded image, validated] --> Img
    Img --> Det[NumPy detectors: Sobel / Otsu / local contrast]
    Det --> Ens[IoU consensus ensemble] --> Boxes[Defect boxes]
    Boxes --> Metrics[Precision / recall / F1 / IoU / ROC AUC]
    API[FastAPI] --> Det
    UI[React 18 + TypeScript] --> API
```

## Quick Start & Verification
```bash
cd backend && pip install -r requirements.txt && pytest -v
python scripts/benchmark_cv.py
cd frontend && npm install && npm run build
```

## Repository layout

```text
backend/    FastAPI inspection API (NumPy detectors, metrics) + pytest suite
frontend/   React 18 + TypeScript inspection UI (Vite)
scripts/    computer-vision benchmark
deploy/     nginx configuration
docs/       architecture overview and ADRs
```
