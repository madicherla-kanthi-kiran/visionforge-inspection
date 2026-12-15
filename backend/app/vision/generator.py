import base64
import io
import numpy as np
from PIL import Image, ImageDraw


def _build_surface(surface_type: str, width: int, height: int, rng: np.random.Generator) -> np.ndarray:
    if surface_type == "pcb":
        base = np.zeros((height, width, 3), dtype=np.uint8)
        base[:, :] = (20, 62, 42)
        noise = rng.integers(-3, 4, size=(height, width, 3), dtype=np.int16)
        arr = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr, mode="RGB")
        draw = ImageDraw.Draw(img)
        # Subtle copper trace lines (low contrast so clean passes QC)
        for y in range(28, height - 20, 38):
            draw.line([(16, y), (width - 16, y)], fill=(32, 82, 56), width=2)
        for x in range(36, width - 24, 52):
            draw.ellipse((x - 5, 24, x + 5, 34), outline=(42, 92, 64), width=1)
        return np.array(img, dtype=np.uint8)

    if surface_type == "wafer":
        base = np.zeros((height, width, 3), dtype=np.uint8)
        base[:, :] = (66, 76, 94)
        noise = rng.integers(-3, 4, size=(height, width, 3), dtype=np.int16)
        arr = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr, mode="RGB")
        draw = ImageDraw.Draw(img)
        for y in range(30, height, 40):
            draw.line([(0, y), (width, y)], fill=(76, 86, 106), width=1)
        for x in range(40, width, 48):
            draw.line([(x, 0), (x, height)], fill=(76, 86, 106), width=1)
        return np.array(img, dtype=np.uint8)

    # brushed metal_plate
    row_streaks = rng.integers(-4, 5, size=(height, 1, 1), dtype=np.int16)
    base = np.full((height, width, 3), 132, dtype=np.int16) + row_streaks
    micro_noise = rng.integers(-3, 4, size=(height, width, 3), dtype=np.int16)
    return np.clip(base + micro_noise, 0, 255).astype(np.uint8)


def _inject_defect(
    draw: ImageDraw.ImageDraw,
    defect: str,
    width: int,
    height: int,
    rng: np.random.Generator,
) -> dict | None:
    if defect == "scratch":
        x1 = int(rng.integers(32, max(36, width // 2)))
        y1 = int(rng.integers(28, max(32, height // 2)))
        dx = int(rng.integers(45, 85))
        dy = int(rng.integers(25, 65))
        x2 = min(width - 20, x1 + dx)
        y2 = min(height - 20, y1 + dy)
        draw.line([(x1, y1), (x2, y2)], fill=(242, 245, 250), width=4)
        return {
            "x": max(0, min(x1, x2) - 4),
            "y": max(0, min(y1, y2) - 4),
            "w": abs(x2 - x1) + 8,
            "h": abs(y2 - y1) + 8,
            "label": "scratch",
            "score": 1.0,
        }

    if defect == "pit":
        cx = int(rng.integers(40, max(44, width - 40)))
        cy = int(rng.integers(40, max(44, height - 40)))
        r = int(rng.integers(10, 18))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(245, 95, 70), outline=(255, 235, 190), width=2)
        return {
            "x": cx - r - 2,
            "y": cy - r - 2,
            "w": 2 * r + 4,
            "h": 2 * r + 4,
            "label": "pit",
            "score": 1.0,
        }

    if defect == "bridge":
        bx = int(rng.integers(40, max(44, width - 70)))
        by = int(rng.integers(35, max(39, height - 55)))
        bw = int(rng.integers(28, 46))
        bh = int(rng.integers(14, 24))
        draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=4, fill=(235, 200, 95))
        return {
            "x": bx - 2,
            "y": by - 2,
            "w": bw + 4,
            "h": bh + 4,
            "label": "bridge",
            "score": 1.0,
        }

    return None


def generate_sample_image(
    surface_type: str = "pcb",
    defect_type: str = "scratch",
    seed: int = 42,
    width: int = 320,
    height: int = 240,
) -> tuple[bytes, str, list[dict]]:
    rng = np.random.default_rng(seed)
    arr = _build_surface(surface_type, width, height, rng)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)

    gt_boxes: list[dict] = []
    if defect_type == "mixed":
        for sub in ("scratch", "pit"):
            box = _inject_defect(draw, sub, width, height, rng)
            if box:
                gt_boxes.append(box)
    elif defect_type != "clean":
        box = _inject_defect(draw, defect_type, width, height, rng)
        if box:
            gt_boxes.append(box)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    b64 = base64.b64encode(png_bytes).decode("ascii")
    return png_bytes, f"data:image/png;base64,{b64}", gt_boxes
