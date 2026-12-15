from app.vision.detectors import decode_image_to_rgb, run_detector
from app.vision.generator import generate_sample_image


def test_clean_sample_passes_qc_across_all_detectors() -> None:
    png_bytes, _, gt = generate_sample_image(surface_type="pcb", defect_type="clean", seed=77)
    assert gt == []
    rgb = decode_image_to_rgb(png_bytes)
    for det in ("sobel_edge", "otsu_adaptive", "local_contrast"):
        boxes, heatmap = run_detector(rgb, detector=det, threshold=0.55)
        assert boxes == [], f"{det} had false positives on clean PCB: {boxes}"
        assert heatmap.startswith("data:image/png;base64,")


def test_defective_samples_detected_by_all_detectors() -> None:
    for defect in ("scratch", "pit", "bridge"):
        png_bytes, _, gt = generate_sample_image(surface_type="metal_plate", defect_type=defect, seed=21)
        assert len(gt) == 1
        rgb = decode_image_to_rgb(png_bytes)
        for det in ("sobel_edge", "otsu_adaptive", "local_contrast"):
            boxes, _ = run_detector(rgb, detector=det, threshold=0.55)
            assert len(boxes) >= 1, f"{det} missed {defect} defect"
