"""Benchmark VisionForge CV detectors + ensemble fusion throughput and ROC AUC."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.vision.detectors import decode_image_to_rgb, run_detector
from app.vision.generator import generate_sample_image
from app.vision.metrics import compute_roc_evaluation


def main() -> None:
    report = []
    for det in ("sobel_edge", "otsu_adaptive", "local_contrast", "ensemble"):
        t0 = time.perf_counter()
        roc = compute_roc_evaluation(surface_type="pcb", detector=det, sample_count=12, seed_start=120)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        # Extra single-frame pass for pure inference latency
        png, _, _ = generate_sample_image(surface_type="pcb", defect_type="scratch", seed=121)
        rgb = decode_image_to_rgb(png)
        t1 = time.perf_counter()
        boxes, _ = run_detector(rgb, detector=det, threshold=0.55)
        frame_ms = round((time.perf_counter() - t1) * 1000.0, 2)
        report.append(
            {
                "detector": det,
                "roc_auc": roc["roc_auc"],
                "best_f1": roc["best_f1"],
                "single_frame_ms": frame_ms,
                "detected_boxes_sample": len(boxes),
                "eval_12_samples_ms": round(elapsed_ms, 1),
            }
        )
    print(json.dumps({"benchmarks": report}, indent=2))


if __name__ == "__main__":
    main()
