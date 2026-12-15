from fastapi.testclient import TestClient


def test_full_inspection_compare_history_and_csv_sanitization(client: TestClient) -> None:
    sample_resp = client.post(
        "/api/samples/generate",
        json={"surface_type": "wafer", "defect_type": "mixed", "seed": 55},
    )
    assert sample_resp.status_code == 200
    sample = sample_resp.json()
    assert len(sample["ground_truth_boxes"]) == 2

    # Inject formula prefix in surface_type to test CSV neutralization
    inspect_resp = client.post(
        "/api/inspect",
        json={
            "image_base64": sample["image_base64"],
            "detector": "sobel_edge",
            "threshold": 0.55,
            "surface_type": "=CMD|'/C calc'!A0",
            "defect_label": "mixed",
            "ground_truth_boxes": sample["ground_truth_boxes"],
        },
    )
    assert inspect_resp.status_code == 200
    data = inspect_resp.json()
    assert data["detected_count"] >= 1
    assert data["passed_qc"] is False
    assert data["metrics"]["recall"] >= 0.5

    compare_resp = client.post(
        "/api/compare",
        json={
            "image_base64": sample["image_base64"],
            "threshold": 0.55,
            "surface_type": "wafer",
            "ground_truth_boxes": sample["ground_truth_boxes"],
        },
    )
    assert compare_resp.status_code == 200
    assert len(compare_resp.json()["results"]) == 3

    roc_resp = client.post(
        "/api/metrics/evaluate",
        json={"surface_type": "pcb", "detector": "local_contrast", "sample_count": 8, "seed_start": 100},
    )
    assert roc_resp.status_code == 200
    assert roc_resp.json()["roc_auc"] >= 0.7

    csv_resp = client.get("/api/export/csv")
    assert csv_resp.status_code == 200
    assert "'=CMD" in csv_resp.text

    stats_resp = client.get("/api/admin/stats")
    assert stats_resp.status_code == 200
    assert stats_resp.json()["total_runs"] == 1


def test_rejects_corrupted_image_upload(client: TestClient) -> None:
    bad_resp = client.post(
        "/api/inspect/upload",
        files={"file": ("broken.png", b"not-a-valid-png-payload-bytes", "image/png")},
    )
    assert bad_resp.status_code == 422
