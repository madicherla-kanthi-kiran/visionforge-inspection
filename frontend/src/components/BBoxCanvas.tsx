import { useEffect, useRef } from "react";
import type { BBox } from "../types";

interface Props {
  imageSrc: string;
  width: number;
  height: number;
  predictions: BBox[];
  groundTruth: BBox[];
  showGroundTruth: boolean;
}

export function BBoxCanvas({
  imageSrc,
  width,
  height,
  predictions,
  groundTruth,
  showGroundTruth,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !imageSrc) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const img = new Image();
    img.onload = () => {
      ctx.clearRect(0, 0, width, height);
      ctx.drawImage(img, 0, 0, width, height);

      if (showGroundTruth) {
        ctx.save();
        ctx.strokeStyle = "#22c55e";
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 4]);
        for (const box of groundTruth) {
          ctx.strokeRect(box.x, box.y, box.w, box.h);
          ctx.fillStyle = "rgba(34, 197, 94, 0.85)";
          ctx.font = "11px sans-serif";
          ctx.fillText(`GT: ${box.label}`, box.x + 2, Math.max(12, box.y - 4));
        }
        ctx.restore();
      }

      ctx.save();
      ctx.strokeStyle = "#f43f5e";
      ctx.lineWidth = 2;
      for (const box of predictions) {
        ctx.strokeRect(box.x, box.y, box.w, box.h);
        ctx.fillStyle = "rgba(244, 63, 94, 0.9)";
        ctx.font = "bold 11px sans-serif";
        const label = `${box.label} ${(box.score * 100).toFixed(0)}%`;
        ctx.fillText(label, box.x + 2, Math.min(height - 4, box.y + box.h + 12));
      }
      ctx.restore();
    };
    img.src = imageSrc;
  }, [imageSrc, width, height, predictions, groundTruth, showGroundTruth]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{
        width: "100%",
        maxWidth: `${width * 1.5}px`,
        height: "auto",
        borderRadius: 10,
        border: "1px solid var(--border)",
        display: "block",
      }}
    />
  );
}
