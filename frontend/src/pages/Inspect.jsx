import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ImageUp, Loader2, ScanSearch } from "lucide-react";
import { api, categoryName, CATEGORY_NAMES } from "../api.js";
import { ErrorBox, PageHeader } from "../components.jsx";
import InspectionResult from "../InspectionResult.jsx";

export default function Inspect() {
  const [category, setCategory] = useState("");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [response, setResponse] = useState(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (!file) return setPreview(null);
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const chooseFile = (selected) => {
    if (!selected) return;
    if (!["image/png", "image/jpeg"].includes(selected.type)) {
      setError("Please choose a PNG or JPG image.");
      return;
    }
    setError("");
    setResponse(null);
    setFile(selected);
  };

  const runInspection = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResponse(null);
    try {
      setResponse(await api.inspect(file, category));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setFile(null);
    setResponse(null);
    setError("");
  };

  return (
    <>
      <PageHeader
        title="New inspection"
        subtitle="Upload a product photo. VisionGuard checks it is the right product, then looks for defects."
      />

      <form className="card inspect-form" onSubmit={runInspection}>
        <label className="field">
          <span>Product</span>
          <select value={category} onChange={(e) => setCategory(e.target.value)} required>
            <option value="" disabled>
              Choose a product…
            </option>
            {Object.entries(CATEGORY_NAMES).map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </label>

        <div
          className={`dropzone ${dragging ? "dragging" : ""} ${preview ? "has-image" : ""}`}
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            chooseFile(e.dataTransfer.files[0]);
          }}
        >
          {preview ? (
            <img src={preview} alt="Selected product" />
          ) : (
            <div className="dropzone-empty">
              <ImageUp size={36} />
              <strong>Drop an image here or click to browse</strong>
              <span>PNG or JPG, up to 15 MB</span>
            </div>
          )}
          <input
            ref={inputRef}
            type="file"
            accept="image/png,image/jpeg"
            hidden
            onChange={(e) => chooseFile(e.target.files[0])}
          />
        </div>

        <div className="form-actions">
          {file && (
            <button type="button" className="button ghost" onClick={reset}>
              Clear
            </button>
          )}
          <button className="button primary" disabled={!file || !category || loading}>
            {loading ? <Loader2 size={18} className="spin" /> : <ScanSearch size={18} />}
            {loading ? "Inspecting…" : "Run inspection"}
          </button>
        </div>
      </form>

      <ErrorBox message={error} />

      {response?.status === "PRODUCT_MISMATCH" && (
        <section className="card mismatch">
          <AlertTriangle size={28} />
          <div>
            <h3>This doesn’t look like a {categoryName(response.selected_category)}</h3>
            <p>
              The product classifier thinks it is a <strong>{categoryName(response.product.predicted_category)}</strong>{" "}
              ({response.product.confidence.toFixed(1)}%). Defect inspection was skipped. Choose the right product and try
              again.
            </p>
            <ul className="top3">
              {response.product.top3.map((p) => (
                <li key={p.category}>
                  <span>{categoryName(p.category)}</span>
                  <div className="bar">
                    <div style={{ width: `${p.confidence}%` }} />
                  </div>
                  <span>{p.confidence.toFixed(1)}%</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      {response?.status === "COMPLETED" && (
        <InspectionResult inspection={response.inspection}>
          <Link className="button ghost" to={`/inspections/${response.inspection.id}`}>
            Open details
          </Link>
        </InspectionResult>
      )}
    </>
  );
}
