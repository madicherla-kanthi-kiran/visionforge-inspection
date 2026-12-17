## Summary
Describe the CV pipeline, evaluation metric, or UI update cleanly.

## Verification Checklist
- [ ] `cd backend && pytest -v` passes with zero warnings
- [ ] `python scripts/benchmark_cv.py` reports expected F1 & ROC AUC
- [ ] `cd frontend && npm run build` passes `tsc --noEmit`
