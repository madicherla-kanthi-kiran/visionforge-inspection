# Contributing — VisionForge Inspection Platform

1. Keep detectors deterministic and benchmarked (`python scripts/benchmark_cv.py`).
2. Verify all backend tests (`cd backend && pytest -v`) and frontend build (`cd frontend && npm run build`).
3. Ensure upload & CSV export security guards remain intact.
