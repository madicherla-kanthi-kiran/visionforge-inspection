# Failure Modes

Known limits, stated plainly. Each entry says what breaks, why, and what to do instead.

## Detection

- **Synthetic textures are not factory imagery.** ROC AUC/F1 of 1.0 on generated PCB/metal/wafer surfaces (docs/BENCHMARKS.md) does not transfer to lighting, blur or contamination in real cameras. Label real frames and re-evaluate per detector.
- **Classical detectors miss low-contrast defects.** Sobel/Otsu/MAD thresholds trade recall for false alarms; the ensemble consensus reduces single-detector noise but cannot invent signal below the noise floor.
- **640px guard downscales large uploads.** Small defects can vanish in resizing; tile large images instead of shrinking them.

## Runtime

- **Pure-NumPy detectors are CPU-bound** (~31-45 ms/frame measured). Batch inspection is sequential; parallelise per frame before line-rate use.
- **Audit DB grows with every inspection.** Export and prune CSV/JSON history on a schedule.
