from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InspectionRun(Base):
    __tablename__ = "inspection_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    surface_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    defect_label: Mapped[str] = mapped_column(String(48), default="unknown", nullable=False)
    detector: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    image_width: Mapped[int] = mapped_column(Integer, nullable=False)
    image_height: Mapped[int] = mapped_column(Integer, nullable=False)
    detected_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    passed_qc: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    precision: Mapped[float | None] = mapped_column(Float, nullable=True)
    recall: Mapped[float | None] = mapped_column(Float, nullable=True)
    f1_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    mean_iou: Mapped[float | None] = mapped_column(Float, nullable=True)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    detections_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    ground_truth_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
