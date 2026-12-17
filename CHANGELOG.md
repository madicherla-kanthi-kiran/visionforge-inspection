# Changelog

## [1.1.0] — Ensemble Consensus & Batch Inspection
- Added multi-detector `ensemble` consensus mode (IoU NMS fusion across Sobel, Otsu, and MAD).
- Added `POST /api/inspect/batch` multi-frame QC pipeline and `scripts/benchmark_cv.py` (`ROC AUC 1.0`, `F1 1.0`).
- Added `docs/ARCHITECTURE.md`, `docs/adr/`, `SECURITY.md`, `Makefile`, `deploy/nginx.conf`, and Pillow 11+ compatibility fix.
