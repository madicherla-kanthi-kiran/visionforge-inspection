# Benchmarks

Measured locally on 2026-12-21 (Python 3.12, single machine, synthetic/local workloads). These are reproducibility checks, not production capacity claims; rerun the command on your hardware before quoting a number.

`python scripts/benchmark_cv.py` (synthetic surfaces, 12 labelled samples per detector)

| Detector | ROC AUC | Best F1 | Single frame |
|---|---|---|---|
| sobel_edge | 1.0 | 1.0 | 30.74 ms |
| otsu_adaptive | 1.0 | 1.0 | 44.94 ms |
| local_contrast | 1.0 | 1.0 | 35.30 ms |
| ensemble | 1.0 | 1.0 | 39.85 ms |

Perfect scores on generated textures show the detectors separate the synthetic defect classes; they are not evidence on real factory imagery. Backend test suite: `7 passed in 6.15s`.
