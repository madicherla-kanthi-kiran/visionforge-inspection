import base64
import csv
import io
import json
import time
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import InspectionRun
from app.schemas import (
    BBox,
    BatchEvaluateRequest,
    BatchEvaluateResponse,
    BatchInspectItem,
    BatchInspectRequest,
    BatchInspectResponse,
    CompareEntry,
    CompareRequest,
    CompareResponse,
    EvalMetrics,
    InspectJsonRequest,
    InspectionResponse,
    InspectionRunOut,
    SampleGenerateRequest,
    SampleGenerateResponse,
)
from app.security import sanitize_csv_cell, validate_image_bytes
from app.vision.detectors import decode_image_to_rgb, run_detector
from app.vision.generator import generate_sample_image
from app.vision.metrics import compute_roc_evaluation, evaluate_boxes

router = APIRouter(prefix="/api", tags=["visionforge"])


def _decode_base64_image(data_uri_or_b64: str) -> bytes:
    raw_str = data_uri_or_b64.split(",", 1)[1] if "," in data_uri_or_b64 else data_uri_or_b64
    try:
        raw_bytes = base64.b64decode(raw_str, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Invalid base64 image payload") from exc
    validate_image_bytes(raw_bytes, get_settings().max_upload_bytes)
    return raw_bytes


def _execute_and_persist(
    db: Session,
    raw_bytes: bytes,
    detector: str,
    threshold: float,
    surface_type: str,
    defect_label: str,
    gt_boxes: list[dict],
) -> InspectionResponse:
    started = time.perf_counter()
    try:
        rgb = decode_image_to_rgb(raw_bytes)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Corrupted or unsupported image format") from exc

    height, width = int(rgb.shape[0]), int(rgb.shape[1])
    detections, heatmap_b64 = run_detector(rgb, detector=detector, threshold=threshold)
    metrics_dict = evaluate_boxes(detections, gt_boxes) if gt_boxes else None
    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
    passed_qc = len(detections) == 0

    run = InspectionRun(
        surface_type=surface_type[:48],
        defect_label=defect_label[:48],
        detector=detector,
        threshold=threshold,
        image_width=width,
        image_height=height,
        detected_count=len(detections),
        passed_qc=passed_qc,
        precision=metrics_dict["precision"] if metrics_dict else None,
        recall=metrics_dict["recall"] if metrics_dict else None,
        f1_score=metrics_dict["f1_score"] if metrics_dict else None,
        mean_iou=metrics_dict["mean_iou"] if metrics_dict else None,
        latency_ms=elapsed_ms,
        detections_json=json.dumps(detections),
        ground_truth_json=json.dumps(gt_boxes),
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    return InspectionResponse(
        run_id=run.id,
        detector=detector,
        threshold=threshold,
        surface_type=run.surface_type,
        defect_label=run.defect_label,
        width=width,
        height=height,
        detected_count=len(detections),
        passed_qc=passed_qc,
        latency_ms=elapsed_ms,
        detections=[BBox(**b) for b in detections],
        metrics=EvalMetrics(**metrics_dict) if metrics_dict else None,
        heatmap_preview_base64=heatmap_b64,
    )


@router.post("/samples/generate", response_model=SampleGenerateResponse)
def generate_sample(payload: SampleGenerateRequest) -> SampleGenerateResponse:
    _, data_uri, gt_boxes = generate_sample_image(
        surface_type=payload.surface_type,
        defect_type=payload.defect_type,
        seed=payload.seed,
        width=payload.width,
        height=payload.height,
    )
    return SampleGenerateResponse(
        surface_type=payload.surface_type,
        defect_type=payload.defect_type,
        seed=payload.seed,
        width=payload.width,
        height=payload.height,
        image_base64=data_uri,
        ground_truth_boxes=[BBox(**b) for b in gt_boxes],
    )


@router.post("/inspect", response_model=InspectionResponse)
def inspect_json(
    payload: InspectJsonRequest,
    db: Annotated[Session, Depends(get_db)],
) -> InspectionResponse:
    raw_bytes = _decode_base64_image(payload.image_base64)
    gt_boxes = [b.model_dump() for b in payload.ground_truth_boxes]
    return _execute_and_persist(
        db=db,
        raw_bytes=raw_bytes,
        detector=payload.detector,
        threshold=payload.threshold,
        surface_type=payload.surface_type,
        defect_label=payload.defect_label,
        gt_boxes=gt_boxes,
    )


@router.post("/inspect/upload", response_model=InspectionResponse)
async def inspect_upload(
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
    detector: str = Form(default="sobel_edge"),
    threshold: float = Form(default=0.55),
    surface_type: str = Form(default="custom_upload"),
) -> InspectionResponse:
    if detector not in ("sobel_edge", "otsu_adaptive", "local_contrast", "ensemble"):
        raise HTTPException(status_code=422, detail="Invalid detector name")
    if not (0.05 <= threshold <= 0.95):
        raise HTTPException(status_code=422, detail="Threshold must be between 0.05 and 0.95")
    raw_bytes = await file.read(get_settings().max_upload_bytes + 1)
    validate_image_bytes(raw_bytes, get_settings().max_upload_bytes)
    return _execute_and_persist(
        db=db,
        raw_bytes=raw_bytes,
        detector=detector,
        threshold=threshold,
        surface_type=surface_type,
        defect_label="uploaded",
        gt_boxes=[],
    )


@router.post("/compare", response_model=CompareResponse)
def compare_detectors(payload: CompareRequest) -> CompareResponse:
    raw_bytes = _decode_base64_image(payload.image_base64)
    try:
        rgb = decode_image_to_rgb(raw_bytes)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Invalid image payload") from exc

    height, width = int(rgb.shape[0]), int(rgb.shape[1])
    gt_boxes = [b.model_dump() for b in payload.ground_truth_boxes]
    entries: list[CompareEntry] = []

    for det in ("sobel_edge", "otsu_adaptive", "local_contrast", "ensemble"):
        started = time.perf_counter()
        detections, _ = run_detector(rgb, detector=det, threshold=payload.threshold)
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        metrics_dict = evaluate_boxes(detections, gt_boxes) if gt_boxes else None
        entries.append(
            CompareEntry(
                detector=det,
                detected_count=len(detections),
                passed_qc=len(detections) == 0,
                latency_ms=elapsed_ms,
                detections=[BBox(**b) for b in detections],
                metrics=EvalMetrics(**metrics_dict) if metrics_dict else None,
            )
        )

    return CompareResponse(width=width, height=height, results=entries)


@router.post("/inspect/batch", response_model=BatchInspectResponse)
def batch_inspect(
    payload: BatchInspectRequest,
    db: Annotated[Session, Depends(get_db)],
) -> BatchInspectResponse:
    cycle = ["clean", "scratch", "pit", "bridge"]
    items: list[BatchInspectItem] = []
    t_total_start = time.perf_counter()
    for i in range(payload.sample_count):
        defect = cycle[i % len(cycle)]
        seed = payload.seed_start + i
        png_bytes, _, gt_boxes = generate_sample_image(
            surface_type=payload.surface_type,
            defect_type=defect,
            seed=seed,
        )
        res = _execute_and_persist(
            db=db,
            raw_bytes=png_bytes,
            detector=payload.detector,
            threshold=payload.threshold,
            surface_type=payload.surface_type,
            defect_label=defect,
            gt_boxes=gt_boxes,
        )
        if defect == "clean":
            f1 = 1.0 if res.passed_qc else 0.0
        else:
            f1 = res.metrics.f1_score if res.metrics else 0.0
        items.append(
            BatchInspectItem(
                seed=seed,
                defect_type=defect,
                passed_qc=res.passed_qc,
                detected_count=res.detected_count,
                f1_score=f1,
                latency_ms=res.latency_ms,
            )
        )
    total_s = max(1e-6, time.perf_counter() - t_total_start)
    return BatchInspectResponse(
        surface_type=payload.surface_type,
        detector=payload.detector,
        sample_count=len(items),
        passed_qc_count=sum(1 for it in items if it.passed_qc),
        avg_f1_score=round(sum(it.f1_score for it in items) / max(1, len(items)), 4),
        throughput_fps=round(len(items) / total_s, 2),
        items=items,
    )


@router.post("/metrics/evaluate", response_model=BatchEvaluateResponse)
def evaluate_batch_metrics(payload: BatchEvaluateRequest) -> BatchEvaluateResponse:
    res = compute_roc_evaluation(
        surface_type=payload.surface_type,
        detector=payload.detector,
        sample_count=payload.sample_count,
        seed_start=payload.seed_start,
    )
    return BatchEvaluateResponse(**res)


@router.get("/history", response_model=list[InspectionRunOut])
def list_history(
    db: Annotated[Session, Depends(get_db)],
    surface_type: str | None = Query(default=None),
    detector: str | None = Query(default=None),
    passed_qc: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[InspectionRunOut]:
    query = db.query(InspectionRun)
    if surface_type:
        query = query.filter(InspectionRun.surface_type == surface_type)
    if detector:
        query = query.filter(InspectionRun.detector == detector)
    if passed_qc is not None:
        query = query.filter(InspectionRun.passed_qc.is_(passed_qc))
    rows = query.order_by(InspectionRun.created_at.desc()).limit(limit).all()
    return [InspectionRunOut.model_validate(r) for r in rows]


@router.get("/export/csv")
def export_history_csv(db: Annotated[Session, Depends(get_db)]) -> Response:
    rows = db.query(InspectionRun).order_by(InspectionRun.created_at.desc()).limit(500).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["id", "surface_type", "defect_label", "detector", "threshold", "detected_count", "passed_qc", "f1_score", "mean_iou", "latency_ms", "created_at"]
    )
    for r in rows:
        writer.writerow(
            [
                r.id,
                sanitize_csv_cell(r.surface_type),
                sanitize_csv_cell(r.defect_label),
                sanitize_csv_cell(r.detector),
                r.threshold,
                r.detected_count,
                r.passed_qc,
                r.f1_score if r.f1_score is not None else "",
                r.mean_iou if r.mean_iou is not None else "",
                r.latency_ms,
                r.created_at.isoformat(),
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="visionforge_inspections.csv"'},
    )


@router.get("/export/json")
def export_history_json(db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    rows = db.query(InspectionRun).order_by(InspectionRun.created_at.desc()).limit(500).all()
    return [
        {
            "id": r.id,
            "surface_type": r.surface_type,
            "defect_label": r.defect_label,
            "detector": r.detector,
            "threshold": r.threshold,
            "detected_count": r.detected_count,
            "passed_qc": r.passed_qc,
            "precision": r.precision,
            "recall": r.recall,
            "f1_score": r.f1_score,
            "mean_iou": r.mean_iou,
            "latency_ms": r.latency_ms,
            "detections": json.loads(r.detections_json),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/admin/stats")
def admin_stats(db: Annotated[Session, Depends(get_db)]) -> dict:
    rows = db.query(InspectionRun).all()
    total = len(rows)
    passed = sum(1 for r in rows if r.passed_qc)
    failed = total - passed
    f1s = [r.f1_score for r in rows if r.f1_score is not None]
    latencies = [r.latency_ms for r in rows]
    by_detector: dict[str, int] = {}
    for r in rows:
        by_detector[r.detector] = by_detector.get(r.detector, 0) + 1

    return {
        "total_runs": total,
        "passed_qc": passed,
        "failed_qc": failed,
        "pass_rate_pct": round((passed / total) * 100.0, 1) if total else 0.0,
        "avg_f1_score": round(sum(f1s) / len(f1s), 4) if f1s else None,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        "by_detector": by_detector,
    }
