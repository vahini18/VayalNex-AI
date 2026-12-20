
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

const API_URL = "http://127.0.0.1:8000";
const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_SIZE = 10 * 1024 * 1024;

export default function DiseaseDetection() {
  const [leaf, setLeaf] = useState(null);
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [modelLoaded, setModelLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    fetch(`${API_URL}/api/health`)
      .then((r) => {
        if (!r.ok) throw new Error("Backend unavailable");
        return r.json();
      })
      .then((data) => {
        if (active) setModelLoaded(data.disease_model_loaded === true);
      })
      .catch(() => {
        if (active) setModelLoaded(false);
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!leaf) {
      setPreview("");
      return;
    }
    const url = URL.createObjectURL(leaf);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [leaf]);

  function selectImage(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setError("");
    setResult(null);

    if (!ALLOWED_TYPES.includes(file.type)) {
      setError("Choose a JPG, PNG, or WEBP image.");
      event.target.value = "";
      return;
    }
    if (file.size > MAX_SIZE) {
      setError("Image size must be 10 MB or smaller.");
      event.target.value = "";
      return;
    }
    setLeaf(file);
  }

  function clearImage() {
    setLeaf(null);
    setResult(null);
    setError("");
  }

  async function predict() {
    if (!leaf || loading) return;
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const body = new FormData();
      body.append("file", leaf);

      const response = await fetch(`${API_URL}/api/disease/predict`, {
        method: "POST",
        body,
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "Prediction failed.");
      }
      setResult(data);
    } catch (err) {
      setError(err.message || "Unable to contact the backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <header className="navbar">
        <Link className="brand" to="/">
          <span className="brand-icon">🌱</span>
          <span className="brand-name">VayalNex <span>AI</span></span>
        </Link>
        <Link className="secondary-link" to="/">← Back to dashboard</Link>
        <span className="crop-tag">🌶️ Chilli Edition</span>
      </header>

      <main className="module-page section">
        <p className="eyebrow">MODULE 01 · CROP HEALTH</p>
        <h1>Disease Detection</h1>
        <p className="section-copy">
          Upload a chilli-leaf photo to get an experimental AI classification.
        </p>

        <div className="module-workspace">
          <section className="module-card">
            <h3>Leaf image workspace</h3>
            <p className="module-description">Supported formats: JPG, PNG, WEBP · Maximum 10 MB</p>

            {!preview ? (
              <label className="drop-zone" htmlFor="leaf-upload">
                <span className="upload-symbol">↑</span>
                <strong>Select a chilli leaf image</strong>
                <span>Choose a file from your device</span>
                <span className="browse-label">Browse files</span>
                <input id="leaf-upload" type="file" accept="image/jpeg,image/png,image/webp" onChange={selectImage} />
              </label>
            ) : (
              <div className="image-preview">
                <img src={preview} alt="Selected chilli leaf" className="leaf-preview" />
                <p className="file-name">{leaf.name}</p>
                <div className="preview-actions">
                  <span className="preview-ready">✓ Image selected</span>
                  <button className="remove-button" type="button" onClick={clearImage} disabled={loading}>Remove</button>
                </div>
              </div>
            )}

            {error && <p className="upload-error" role="alert">{error}</p>}

            <button className="primary-button predict-button" type="button" onClick={predict} disabled={!leaf || loading || !modelLoaded}>
              {loading ? "Analysing image..." : !modelLoaded ? "Model unavailable" : "Detect Disease →"}
            </button>
            {!modelLoaded && <p className="prediction-progress">Start the FastAPI backend and confirm the model is loaded.</p>}
          </section>

          <section className="module-card result-panel">
            <p className="eyebrow">ANALYSIS RESULT</p>
            {!result && !loading && (
              <div className="empty-result">
                <span className="visual-leaf">🌿</span>
                <h3>Your result will appear here</h3>
                <p className="module-description">Select an image and run the model to view its leading prediction.</p>
              </div>
            )}
            {loading && <p className="prediction-progress" role="status">The model is analysing your image. Please wait…</p>}
            {result && (
              <div className="prediction-result" aria-live="polite">
                <div className="result-heading">
                  <span className="result-check">✓</span>
                  <div><span className="result-eyebrow">MODEL PREDICTION</span><h2>{result.predicted_class}</h2></div>
                </div>
                <div className="confidence-row"><span>Model confidence</span><strong>{result.confidence_percent.toFixed(2)}%</strong></div>
                <div className="confidence-track" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={result.confidence_percent} aria-label="Model confidence">
                  <div className="confidence-fill" style={{ width: `${Math.min(100, Math.max(0, result.confidence_percent))}%` }} />
                </div>
                <h4 className="top-predictions-title">Top predictions</h4>
                <div className="top-predictions">
                  {result.top_predictions.map((item) => (
                    <div className="top-prediction-row" key={item.class_name}>
                      <span>{item.class_name}</span><strong>{item.confidence_percent.toFixed(2)}%</strong>
                    </div>
                  ))}
                </div>
                <p className="prediction-notice">{result.notice}</p>
              </div>
            )}
          </section>
        </div>
      </main>

      <footer className="footer">
        <Link className="footer-brand" to="/">VayalNex <span>AI</span></Link>
        <p>Experimental chilli-leaf classification · Verify results with an agricultural expert.</p>
      </footer>
    </div>
  );
}
