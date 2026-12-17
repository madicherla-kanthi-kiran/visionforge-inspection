# ADR-001: Pure-NumPy Deterministic AOI Detectors & Ensemble Consensus

- **Status**: Accepted
- **Context**: Industrial optical inspection platforms often break across OS environments when compiled C++ OpenCV/YOLO runtime wheels are unavailable or opaque to threshold tuning.
- **Decision**: Implement three transparent, pure-NumPy + Pillow computer-vision detectors (`sobel_edge`, `otsu_adaptive`, `local_contrast`) plus IoU consensus `ensemble` fusion and sparse 8-connected BFS box extraction.
- **Consequences**: Zero native OpenCV wheel lock-in, deterministic millisecond inference on laptop CPUs, and quantitative ground-truth IoU/ROC-AUC benchmarking across every threshold.
