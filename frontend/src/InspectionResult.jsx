import { CheckCircle2, Download, XCircle } from "lucide-react";
import { api, categoryName, formatDate } from "./api.js";
import { SeverityBadge, Stat } from "./components.jsx";

// Full result of one inspection: verdict, measurements and the two images.
export default function InspectionResult({ inspection, children }) {
  const passed = inspection.decision === "PASS";
  const Icon = passed ? CheckCircle2 : XCircle;

  return (
    <section className="card result">
      <div className={`verdict ${passed ? "verdict-pass" : "verdict-reject"}`}>
        <Icon size={40} />
        <div>
          <span className="verdict-label">{passed ? "No defects found" : "Defect detected"}</span>
          <strong>{inspection.decision}</strong>
        </div>
        <div className="verdict-meta">
          <span>{inspection.code}</span>
          <span>{categoryName(inspection.category)}</span>
          <span>{formatDate(inspection.created_at)}</span>
        </div>
      </div>

      <div className="stats-row">
        <Stat label="Severity" value={<SeverityBadge severity={inspection.severity} />} />
        <Stat label="Defect regions" value={inspection.defect_regions} />
        <Stat label="Affected area" value={`${inspection.affected_area.toFixed(2)}%`} hint="of the product surface" />
        <Stat label="Defect confidence" value={`${inspection.max_confidence.toFixed(1)}%`} hint="highest region" />
        <Stat
          label="Product check"
          value={`${(inspection.product_confidence ?? 0).toFixed(1)}%`}
          hint={`classified as ${categoryName(inspection.predicted_category)}`}
        />
      </div>

      <div className="image-pair">
        <figure>
          <img src={api.imageUrl(inspection.original_image)} alt="Uploaded product" />
          <figcaption>Original</figcaption>
        </figure>
        <figure>
          <img src={api.imageUrl(inspection.result_image)} alt="Inspection result" />
          <figcaption>Defects in red · area outside the product dimmed</figcaption>
        </figure>
      </div>

      <div className="result-actions">
        <a className="button secondary" href={api.reportUrl(inspection.id)}>
          <Download size={16} /> PDF report
        </a>
        {children}
      </div>
    </section>
  );
}
