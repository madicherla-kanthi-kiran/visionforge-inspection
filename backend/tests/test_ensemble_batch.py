from fastapi.testclient import TestClient


def test_ensemble_consensus_and_batch_inspection(client: TestClient) -> None:
    batch_resp = client.post(
        "/api/inspect/batch",
        json={
            "surface_type": "pcb",
            "detector": "ensemble",
            "threshold": 0.55,
            "sample_count": 4,
            "seed_start": 300,
        },
    )
    assert batch_resp.status_code == 200
    body = batch_resp.json()
    assert body["sample_count"] == 4
    assert body["detector"] == "ensemble"
    assert body["avg_f1_score"] >= 0.75
    assert body["throughput_fps"] > 0

    compare_resp = client.post(
        "/api/compare",
        json={
            "image_base64": client.post(
                "/api/samples/generate",
                json={"surface_type": "metal_plate", "defect_type": "scratch", "seed": 19},
            ).json()["image_base64"],
            "threshold": 0.55,
            "surface_type": "metal_plate",
            "ground_truth_boxes": [],
        },
    )
    assert compare_resp.status_code == 200
    detectors = [r["detector"] for r in compare_resp.json()["results"]]
    assert detectors == ["sobel_edge", "otsu_adaptive", "local_contrast", "ensemble"]
