from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


SurfaceType = Literal["pcb", "metal_plate", "wafer"]
DefectType = Literal["clean", "scratch", "pit", "bridge", "mixed"]
DetectorType = Literal["sobel_edge", "otsu_adaptive", "local_contrast", "ensemble"]


class BBox(BaseModel):
    x: int
    y: int
    w: int
    h: int
    label: str
    score: float


class SampleGenerateRequest(StrictSchema):
    surface_type: SurfaceType = "pcb"
    defect_type: DefectType = "scratch"
    seed: int = Field(default=42, ge=0, le=999_999)
    width: int = Field(default=320, ge=160, le=640)
    height: int = Field(default=240, ge=120, le=480)


class SampleGenerateResponse(BaseModel):
    surface_type: str
    defect_type: str
    seed: int
    width: int
    height: int
    image_base64: str
    ground_truth_boxes: list[BBox]


class InspectJsonRequest(StrictSchema):
    image_base64: str = Field(min_length=32, max_length=8_000_000)
    detector: DetectorType = "sobel_edge"
    threshold: float = Field(default=0.55, ge=0.05, le=0.95)
    surface_type: str = Field(default="pcb", max_length=48)
    defect_label: str = Field(default="unknown", max_length=48)
    ground_truth_boxes: list[BBox] = Field(default_factory=list)


class EvalMetrics(BaseModel):
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    f1_score: float
    mean_iou: float


class InspectionResponse(BaseModel):
    run_id: int
    detector: str
    threshold: float
    surface_type: str
    defect_label: str
    width: int
    height: int
    detected_count: int
    passed_qc: bool
    latency_ms: float
    detections: list[BBox]
    metrics: EvalMetrics | None = None
    heatmap_preview_base64: str


class CompareRequest(StrictSchema):
    image_base64: str = Field(min_length=32, max_length=8_000_000)
    threshold: float = Field(default=0.55, ge=0.05, le=0.95)
    surface_type: str = Field(default="pcb", max_length=48)
    ground_truth_boxes: list[BBox] = Field(default_factory=list)


class CompareEntry(BaseModel):
    detector: str
    detected_count: int
    passed_qc: bool
    latency_ms: float
    detections: list[BBox]
    metrics: EvalMetrics | None = None


class CompareResponse(BaseModel):
    width: int
    height: int
    results: list[CompareEntry]


class BatchEvaluateRequest(StrictSchema):
    surface_type: SurfaceType = "pcb"
    detector: DetectorType = "sobel_edge"
    sample_count: int = Field(default=12, ge=4, le=24)
    seed_start: int = Field(default=100, ge=0, le=100_000)


class RocPoint(BaseModel):
    threshold: float
    fpr: float
    tpr: float
    precision: float
    recall: float
    f1_score: float


class BatchEvaluateResponse(BaseModel):
    detector: str
    surface_type: str
    sample_count: int
    roc_auc: float
    best_threshold: float
    best_f1: float
    confusion_matrix: dict[str, int]
    roc_curve: list[RocPoint]


class BatchInspectRequest(StrictSchema):
    surface_type: SurfaceType = "pcb"
    detector: DetectorType = "ensemble"
    threshold: float = Field(default=0.55, ge=0.05, le=0.95)
    sample_count: int = Field(default=8, ge=2, le=24)
    seed_start: int = Field(default=200, ge=0, le=100_000)


class BatchInspectItem(BaseModel):
    seed: int
    defect_type: str
    passed_qc: bool
    detected_count: int
    f1_score: float
    latency_ms: float


class BatchInspectResponse(BaseModel):
    surface_type: str
    detector: str
    sample_count: int
    passed_qc_count: int
    avg_f1_score: float
    throughput_fps: float
    items: list[BatchInspectItem]


class InspectionRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    surface_type: str
    defect_label: str
    detector: str
    threshold: float
    image_width: int
    image_height: int
    detected_count: int
    passed_qc: bool
    precision: float | None
    recall: float | None
    f1_score: float | None
    mean_iou: float | None
    latency_ms: float
    created_at: datetime
