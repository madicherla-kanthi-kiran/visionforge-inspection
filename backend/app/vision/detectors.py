import base64
import io
from collections import deque

import numpy as np
from PIL import Image

from app.vision.metrics import box_iou


def decode_image_to_rgb(image_bytes: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(image_bytes)) as verify_img:
        verify_img.verify()
    with Image.open(io.BytesIO(image_bytes)) as img:
        rgb = img.convert("RGB")
        # Normalize very large images safely to max 640px edge for predictable laptop RAM/latency
        max_dim = max(rgb.size)
        if max_dim > 640:
            scale = 640.0 / max_dim
            rgb = rgb.resize((max(32, int(rgb.width * scale)), max(32, int(rgb.height * scale))))
        return np.array(rgb, dtype=np.float32)


def _box_blur_gray(gray: np.ndarray, radius: int = 3) -> np.ndarray:
    k = 2 * radius + 1
    padded = np.pad(gray, radius, mode="edge")
    csum = np.cumsum(padded, axis=0)
    csum = np.vstack([np.zeros((1, padded.shape[1]), dtype=np.float32), csum])
    vert = (csum[k:, :] - csum[:-k, :]) / k
    csum2 = np.cumsum(vert, axis=1)
    csum2 = np.hstack([np.zeros((vert.shape[0], 1), dtype=np.float32), csum2])
    return (csum2[:, k:] - csum2[:, :-k]) / k


def _sobel_magnitude(gray: np.ndarray) -> np.ndarray:
    p = np.pad(gray, 1, mode="edge")
    gx = (
        (p[:-2, 2:] + 2.0 * p[1:-1, 2:] + p[2:, 2:])
        - (p[:-2, :-2] + 2.0 * p[1:-1, :-2] + p[2:, :-2])
    )
    gy = (
        (p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:])
        - (p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:])
    )
    mag = np.sqrt(gx * gx + gy * gy)
    return mag / 4.0


def _otsu_threshold(values: np.ndarray) -> float:
    flat = np.clip(values, 0, 255).astype(np.uint8).ravel()
    hist = np.bincount(flat, minlength=256).astype(np.float64)
    total = flat.size
    if total == 0:
        return 128.0
    sum_total = np.dot(np.arange(256, dtype=np.float64), hist)
    sum_b = 0.0
    w_b = 0.0
    max_var = -1.0
    thresh = 128.0
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_total - sum_b) / w_f
        between = w_b * w_f * (m_b - m_f) ** 2
        if between > max_var:
            max_var = between
            thresh = float(t)
    return thresh


def _extract_components(mask: np.ndarray, score_map: np.ndarray, min_area: int = 24) -> list[dict]:
    h, w = mask.shape
    coords = np.argwhere(mask)
    if coords.shape[0] == 0:
        return []
    # Guard against full-image noise saturation when threshold is very low
    if coords.shape[0] > int(0.45 * h * w):
        return [{
            "x": 0,
            "y": 0,
            "w": w,
            "h": h,
            "label": "saturated_anomaly",
            "score": float(round(float(np.mean(score_map)), 3)),
        }]

    visited = np.zeros_like(mask, dtype=bool)
    raw_boxes: list[dict] = []
    neighbors = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))

    for sy, sx in coords:
        if visited[sy, sx]:
            continue
        q = deque([(int(sy), int(sx))])
        visited[sy, sx] = True
        min_y, max_y = int(sy), int(sy)
        min_x, max_x = int(sx), int(sx)
        area = 0
        score_sum = 0.0
        while q:
            cy, cx = q.popleft()
            area += 1
            score_sum += float(score_map[cy, cx])
            if cy < min_y:
                min_y = cy
            if cy > max_y:
                max_y = cy
            if cx < min_x:
                min_x = cx
            if cx > max_x:
                max_x = cx
            for dy, dx in neighbors:
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
        if area >= min_area:
            bw = max_x - min_x + 1
            bh = max_y - min_y + 1
            aspect = max(bw / max(1, bh), bh / max(1, bw))
            label = "scratch" if aspect >= 2.1 else ("bridge" if bw >= 22 else "pit")
            mean_score = min(0.99, max(0.35, score_sum / max(1, area)))
            raw_boxes.append(
                {
                    "x": max(0, min_x - 2),
                    "y": max(0, min_y - 2),
                    "w": min(w - max(0, min_x - 2), bw + 4),
                    "h": min(h - max(0, min_y - 2), bh + 4),
                    "label": label,
                    "score": round(mean_score, 3),
                }
            )

    return _merge_nearby_boxes(raw_boxes)


def _merge_nearby_boxes(boxes: list[dict], pad: int = 8) -> list[dict]:
    if len(boxes) <= 1:
        return boxes
    merged = list(boxes)
    changed = True
    while changed:
        changed = False
        next_boxes: list[dict] = []
        while merged:
            cur = merged.pop(0)
            i = 0
            while i < len(merged):
                other = merged[i]
                expanded = {**cur, "x": cur["x"] - pad, "y": cur["y"] - pad, "w": cur["w"] + 2 * pad, "h": cur["h"] + 2 * pad}
                if box_iou(expanded, other) > 0.0:
                    x1 = min(cur["x"], other["x"])
                    y1 = min(cur["y"], other["y"])
                    x2 = max(cur["x"] + cur["w"], other["x"] + other["w"])
                    y2 = max(cur["y"] + cur["h"], other["y"] + other["h"])
                    cur = {
                        "x": x1,
                        "y": y1,
                        "w": x2 - x1,
                        "h": y2 - y1,
                        "label": cur["label"] if (cur["w"] * cur["h"]) >= (other["w"] * other["h"]) else other["label"],
                        "score": round(max(cur["score"], other["score"]), 3),
                    }
                    merged.pop(i)
                    changed = True
                else:
                    i += 1
            next_boxes.append(cur)
        merged = next_boxes
    merged.sort(key=lambda b: b["score"], reverse=True)
    return merged[:25]


def _render_heatmap_png(score_map: np.ndarray) -> str:
    norm = np.clip(score_map, 0.0, 1.0)
    r = np.clip(norm * 255.0 * 1.35, 0, 255).astype(np.uint8)
    g = np.clip((norm ** 2) * 180.0, 0, 255).astype(np.uint8)
    b = np.clip((1.0 - norm) * 90.0 + 30.0, 0, 255).astype(np.uint8)
    rgb = np.stack([r, g, b], axis=-1)
    img = Image.fromarray(rgb).resize((160, 120))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _run_single_detector(
    rgb: np.ndarray,
    gray: np.ndarray,
    residual: np.ndarray,
    chroma_resid: np.ndarray,
    detector: str,
    threshold: float,
) -> tuple[list[dict], np.ndarray]:
    if detector == "sobel_edge":
        smooth = _box_blur_gray(gray, radius=1)
        mag = _sobel_magnitude(smooth)
        combined = np.maximum(mag, 0.75 * residual + 0.35 * chroma_resid)
        score_map = np.clip(combined / 85.0, 0.0, 1.0)
        cutoff = max(0.20, 0.95 - threshold * 0.72)
        mask = score_map >= cutoff
        boxes = _extract_components(mask, score_map, min_area=20)
        return boxes, score_map

    if detector == "otsu_adaptive":
        signal = np.clip(residual * 2.2 + chroma_resid * 1.1, 0, 255)
        otsu_t = max(78.0, _otsu_threshold(signal))
        scale = 1.45 - threshold * 0.65
        score_map = np.clip(signal / max(1.0, otsu_t * scale), 0.0, 1.0)
        mask = signal >= (otsu_t * scale)
        boxes = _extract_components(mask, score_map, min_area=24)
        return boxes, score_map

    if detector == "local_contrast":
        med = float(np.median(residual))
        mad = float(np.median(np.abs(residual - med))) + 1.5
        z_map = (residual + 0.6 * chroma_resid - med) / (1.4826 * mad)
        z_cutoff = max(3.5, 16.0 - threshold * 14.0)
        score_map = np.clip(z_map / max(1.0, z_cutoff * 1.4), 0.0, 1.0)
        mask = z_map >= z_cutoff
        boxes = _extract_components(mask, score_map, min_area=22)
        return boxes, score_map

    raise ValueError(f"Unknown detector: {detector}")


def _fuse_ensemble_boxes(all_boxes: list[list[dict]], min_votes: int = 2) -> list[dict]:
    """Consensus NMS fusion across multiple independent detectors."""
    candidates: list[tuple[int, dict]] = []
    for det_idx, boxes in enumerate(all_boxes):
        for box in boxes:
            candidates.append((det_idx, box))
    if not candidates:
        return []

    used: set[int] = set()
    fused: list[dict] = []
    for i, (src_i, box_i) in enumerate(candidates):
        if i in used:
            continue
        cluster = [(src_i, box_i)]
        used.add(i)
        for j in range(i + 1, len(candidates)):
            if j in used:
                continue
            src_j, box_j = candidates[j]
            if box_iou(box_i, box_j) >= 0.20:
                cluster.append((src_j, box_j))
                used.add(j)
        distinct_voters = len({src for src, _ in cluster})
        max_conf = max(b["score"] for _, b in cluster)
        if distinct_voters >= min_votes or max_conf >= 0.90:
            x1 = min(b["x"] for _, b in cluster)
            y1 = min(b["y"] for _, b in cluster)
            x2 = max(b["x"] + b["w"] for _, b in cluster)
            y2 = max(b["y"] + b["h"] for _, b in cluster)
            best_label = max((b for _, b in cluster), key=lambda b: b["score"])["label"]
            fused.append(
                {
                    "x": x1,
                    "y": y1,
                    "w": x2 - x1,
                    "h": y2 - y1,
                    "label": best_label,
                    "score": round(sum(b["score"] for _, b in cluster) / len(cluster), 3),
                }
            )
    fused.sort(key=lambda b: b["score"], reverse=True)
    return fused[:25]


def run_detector(rgb: np.ndarray, detector: str, threshold: float = 0.55) -> tuple[list[dict], str]:
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    local_bg = _box_blur_gray(gray, radius=11)
    residual = np.abs(gray - local_bg)
    color_diff = np.max(rgb, axis=2) - np.min(rgb, axis=2)
    bg_color = _box_blur_gray(color_diff, radius=11)
    chroma_resid = np.abs(color_diff - bg_color)

    if detector == "ensemble":
        all_boxes: list[list[dict]] = []
        maps: list[np.ndarray] = []
        for base_det in ("sobel_edge", "otsu_adaptive", "local_contrast"):
            boxes, smap = _run_single_detector(rgb, gray, residual, chroma_resid, base_det, threshold)
            all_boxes.append(boxes)
            maps.append(smap)
        fused = _fuse_ensemble_boxes(all_boxes, min_votes=2)
        blended_map = np.mean(np.stack(maps, axis=0), axis=0)
        return fused, _render_heatmap_png(blended_map)

    boxes, score_map = _run_single_detector(rgb, gray, residual, chroma_resid, detector, threshold)
    return boxes, _render_heatmap_png(score_map)
