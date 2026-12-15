from app.vision.generator import generate_sample_image


def box_iou(a: dict, b: dict) -> float:
    ax1, ay1 = a["x"], a["y"]
    ax2, ay2 = ax1 + a["w"], ay1 + a["h"]
    bx1, by1 = b["x"], b["y"]
    bx2, by2 = bx1 + b["w"], by1 + b["h"]

    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0, ix2 - ix1)
    ih = max(0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    union = (a["w"] * a["h"]) + (b["w"] * b["h"]) - inter
    return float(inter) / float(max(1, union))


def evaluate_boxes(
    preds: list[dict],
    gts: list[dict],
    iou_threshold: float = 0.25,
) -> dict:
    matched_gt: set[int] = set()
    ious: list[float] = []
    tp = 0
    fp = 0

    for pred in preds:
        best_iou = 0.0
        best_idx = -1
        for gi, gt in enumerate(gts):
            if gi in matched_gt:
                continue
            iou = box_iou(pred, gt)
            if iou > best_iou:
                best_iou = iou
                best_idx = gi
        if best_idx >= 0 and best_iou >= iou_threshold:
            matched_gt.add(best_idx)
            ious.append(best_iou)
            tp += 1
        else:
            fp += 1

    fn = max(0, len(gts) - len(matched_gt))
    precision = round(tp / max(1, tp + fp), 4) if (tp + fp) > 0 else (1.0 if len(gts) == 0 else 0.0)
    recall = round(tp / max(1, tp + fn), 4) if (tp + fn) > 0 else 1.0
    f1 = round((2 * precision * recall) / max(1e-8, precision + recall), 4) if (precision + recall) > 0 else 0.0
    mean_iou = round(sum(ious) / len(ious), 4) if ious else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "mean_iou": mean_iou,
    }


def compute_roc_evaluation(
    surface_type: str,
    detector: str,
    sample_count: int = 12,
    seed_start: int = 100,
) -> dict:
    from app.vision.detectors import decode_image_to_rgb, run_detector

    defect_cycle = ["clean", "scratch", "pit", "bridge"]
    dataset: list[tuple[object, list[dict], bool]] = []
    for i in range(sample_count):
        defect = defect_cycle[i % len(defect_cycle)]
        png_bytes, _, gt = generate_sample_image(
            surface_type=surface_type,
            defect_type=defect,
            seed=seed_start + i,
        )
        rgb = decode_image_to_rgb(png_bytes)
        dataset.append((rgb, gt, defect != "clean"))

    thresholds = [0.20, 0.35, 0.50, 0.65, 0.80, 0.90]
    curve: list[dict] = []
    best_f1 = -1.0
    best_thresh = 0.55
    best_cm = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}

    for thr in thresholds:
        img_tp = img_fp = img_fn = img_tn = 0
        for rgb, gt, is_defective in dataset:
            preds, _ = run_detector(rgb, detector, threshold=thr)
            predicted_defective = len(preds) > 0
            if is_defective and predicted_defective:
                img_tp += 1
            elif not is_defective and predicted_defective:
                img_fp += 1
            elif is_defective and not predicted_defective:
                img_fn += 1
            else:
                img_tn += 1

        tpr = round(img_tp / max(1, img_tp + img_fn), 4)
        fpr = round(img_fp / max(1, img_fp + img_tn), 4)
        prec = round(img_tp / max(1, img_tp + img_fp), 4) if (img_tp + img_fp) > 0 else 1.0
        rec = tpr
        f1 = round((2 * prec * rec) / max(1e-8, prec + rec), 4) if (prec + rec) > 0 else 0.0
        curve.append(
            {
                "threshold": thr,
                "fpr": fpr,
                "tpr": tpr,
                "precision": prec,
                "recall": rec,
                "f1_score": f1,
            }
        )
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = thr
            best_cm = {"tp": img_tp, "fp": img_fp, "fn": img_fn, "tn": img_tn}

    # Trapezoidal ROC AUC over (0,0) -> sorted (fpr, tpr) -> (1,1)
    points = [(0.0, 0.0)] + sorted((p["fpr"], p["tpr"]) for p in curve) + [(1.0, 1.0)]
    auc = 0.0
    for i in range(1, len(points)):
        dx = points[i][0] - points[i - 1][0]
        avg_y = 0.5 * (points[i][1] + points[i - 1][1])
        auc += dx * avg_y
    auc = round(max(0.0, min(1.0, auc)), 4)

    return {
        "detector": detector,
        "surface_type": surface_type,
        "sample_count": sample_count,
        "roc_auc": auc,
        "best_threshold": best_thresh,
        "best_f1": round(max(0.0, best_f1), 4),
        "confusion_matrix": best_cm,
        "roc_curve": curve,
    }
