import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, categoryName, CATEGORY_NAMES, formatDate } from "../api.js";
import { DecisionBadge, ErrorBox, PageHeader, SeverityBadge } from "../components.jsx";

export default function History() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [decision, setDecision] = useState("");
  const [category, setCategory] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    api
      .inspections({ decision, category })
      .then(setRows)
      .catch((err) => setError(err.message));
  }, [decision, category]);

  return (
    <>
      <PageHeader title="Inspection history" subtitle="Every inspection is saved with its images and measurements.">
        <select value={decision} onChange={(e) => setDecision(e.target.value)}>
          <option value="">All decisions</option>
          <option value="PASS">Pass</option>
          <option value="REJECT">Reject</option>
        </select>
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All products</option>
          {Object.entries(CATEGORY_NAMES).map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </PageHeader>

      <ErrorBox message={error} />

      <div className="card table-card">
        {rows === null ? (
          <p className="empty">Loading…</p>
        ) : rows.length === 0 ? (
          <p className="empty">No inspections yet. Run one from “New inspection”.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th></th>
                <th>Code</th>
                <th>Product</th>
                <th>Decision</th>
                <th>Severity</th>
                <th className="num">Regions</th>
                <th className="num">Affected area</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id} onClick={() => navigate(`/inspections/${row.id}`)}>
                  <td>
                    <img className="thumb" src={api.imageUrl(row.result_image)} alt="" />
                  </td>
                  <td className="mono">{row.code}</td>
                  <td>{categoryName(row.category)}</td>
                  <td>
                    <DecisionBadge decision={row.decision} />
                  </td>
                  <td>
                    <SeverityBadge severity={row.severity} />
                  </td>
                  <td className="num">{row.defect_regions}</td>
                  <td className="num">{row.affected_area.toFixed(2)}%</td>
                  <td className="muted">{formatDate(row.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
