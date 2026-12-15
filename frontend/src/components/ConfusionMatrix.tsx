export function ConfusionMatrix({ cm }: { cm: { tp: number; fp: number; fn: number; tn: number } }) {
  return (
    <div className="cm-grid" role="table" aria-label="Confusion matrix">
      <div className="cm-cell ok">
        <div className="kpi-label">True Positive</div>
        <div className="kpi-value">{cm.tp}</div>
      </div>
      <div className="cm-cell warn">
        <div className="kpi-label">False Positive</div>
        <div className="kpi-value">{cm.fp}</div>
      </div>
      <div className="cm-cell danger">
        <div className="kpi-label">False Negative</div>
        <div className="kpi-value">{cm.fn}</div>
      </div>
      <div className="cm-cell ok">
        <div className="kpi-label">True Negative</div>
        <div className="kpi-value">{cm.tn}</div>
      </div>
    </div>
  );
}
