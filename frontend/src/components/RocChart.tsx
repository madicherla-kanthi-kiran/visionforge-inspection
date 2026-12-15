import type { RocPoint } from "../types";

export function RocChart({ curve, auc }: { curve: RocPoint[]; auc: number }) {
  const size = 240;
  const pad = 28;
  const plot = size - pad * 2;
  const sorted = [...curve].sort((a, b) => a.fpr - b.fpr);
  const pts = [
    [0, 0],
    ...sorted.map((p) => [p.fpr, p.tpr]),
    [1, 1],
  ];
  const polylinePoints = pts
    .map(([x, y]) => `${pad + x * plot},${size - pad - y * plot}`)
    .join(" ");

  return (
    <svg viewBox={`0 0 ${size} ${size}`} style={{ width: "100%", maxWidth: 300 }} role="img" aria-label="ROC curve">
      <rect x={pad} y={pad} width={plot} height={plot} fill="none" stroke="var(--border)" />
      <line
        x1={pad}
        y1={size - pad}
        x2={size - pad}
        y2={pad}
        stroke="var(--muted)"
        strokeDasharray="4 4"
        strokeWidth="1"
      />
      <polyline fill="none" stroke="var(--accent)" strokeWidth="2.5" points={polylinePoints} />
      {sorted.map((p) => (
        <circle
          key={p.threshold}
          cx={pad + p.fpr * plot}
          cy={size - pad - p.tpr * plot}
          r="3.5"
          fill="var(--accent)"
        />
      ))}
      <text x={size / 2} y={18} textAnchor="middle" fill="currentColor" fontSize="12" fontWeight="600">
        ROC Curve (AUC = {auc.toFixed(3)})
      </text>
      <text x={size / 2} y={size - 6} textAnchor="middle" fill="var(--muted)" fontSize="10">
        False Positive Rate (FPR)
      </text>
    </svg>
  );
}
