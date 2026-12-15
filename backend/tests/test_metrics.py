from app.vision.metrics import box_iou, compute_roc_evaluation, evaluate_boxes


def test_box_iou_and_evaluate_boxes() -> None:
    gt = [{"x": 20, "y": 20, "w": 40, "h": 40, "label": "pit", "score": 1.0}]
    pred_good = [{"x": 22, "y": 22, "w": 38, "h": 38, "label": "pit", "score": 0.9}]
    pred_miss = [{"x": 200, "y": 150, "w": 20, "h": 20, "label": "pit", "score": 0.6}]

    assert box_iou(gt[0], pred_good[0]) > 0.75
    m_good = evaluate_boxes(pred_good, gt)
    assert m_good["tp"] == 1
    assert m_good["fp"] == 0
    assert m_good["f1_score"] == 1.0

    m_miss = evaluate_boxes(pred_miss, gt)
    assert m_miss["tp"] == 0
    assert m_miss["fp"] == 1
    assert m_miss["fn"] == 1
    assert m_miss["f1_score"] == 0.0


def test_roc_curve_evaluation_high_auc() -> None:
    res = compute_roc_evaluation(surface_type="pcb", detector="sobel_edge", sample_count=8, seed_start=10)
    assert 0.7 <= res["roc_auc"] <= 1.0
    assert len(res["roc_curve"]) == 6
    assert sum(res["confusion_matrix"].values()) == 8
