# Roadmap

Industrial surface-defect inspection with classical detectors (Sobel, Otsu,
MAD), batch QC and IoU/ROC-AUC evaluation. FastAPI, NumPy,
React/TypeScript, 7 tests.

## Now
- Threshold calibration report: ROC curve and the chosen operating point
  on labelled examples, instead of a hand-picked threshold.
- Batch QC summary export (CSV) with per-image verdicts.

## Next
- A small labelled defect set with a fixed train/eval split so detector
  changes are measured, not eyeballed.
- Latency benchmark per image size.

## Later
- Optional learned detector compared against the classical baseline on
  the same split.

## Not planned
- Reporting accuracy without the dataset and split behind it.
