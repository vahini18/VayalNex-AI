
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

const API_URL = "http://127.0.0.1:8000";

const fields = [
  { name: "ph", label: "Soil pH", unit: "0–14", placeholder: "e.g. 6.5", min: 0, max: 14, step: 0.1 },
  { name: "ec_ds_m", label: "Electrical conductivity (EC)", unit: "dS/m", placeholder: "e.g. 0.8", min: 0, step: 0.01 },
  { name: "organic_carbon_percent", label: "Organic carbon", unit: "%", placeholder: "e.g. 0.6", min: 0, step: 0.01 },
  { name: "nitrogen_kg_ha", label: "Available nitrogen", unit: "kg/ha", placeholder: "Lab report value", min: 0, step: 0.1 },
  { name: "phosphorus_kg_ha", label: "Available phosphorus", unit: "kg/ha", placeholder: "Lab report value", min: 0, step: 0.1 },
  { name: "potassium_kg_ha", label: "Available potassium", unit: "kg/ha", placeholder: "Lab report value", min: 0, step: 0.1 },
];

const initialValues = {
  ph: "",
  ec_ds_m: "",
  organic_carbon_percent: "",
  nitrogen_kg_ha: "",
  phosphorus_kg_ha: "",
  potassium_kg_ha: "",
};

export default function SoilIntelligence() {
  const [values, setValues] = useState(initialValues);
  const [report, setReport] = useState(null);
  const [reportUrl, setReportUrl] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [apiReady, setApiReady] = useState(false);

  useEffect(() => {
    let active = true;

    fetch(`${API_URL}/api/health`)
      .then((response) => {
        if (!response.ok) throw new Error("Backend unavailable");
        return response.json();
      })
      .then(() => {
        if (active) setApiReady(true);
      })
      .catch(() => {
        if (active) setApiReady(false);
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!report || report.type === "application/pdf") {
      setReportUrl("");
      return;
    }

    const url = URL.createObjectURL(report);
    setReportUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [report]);

  function updateValue(event) {
    const { name, value } = event.target;
    setValues((previous) => ({ ...previous, [name]: value }));
  }

  function selectReport(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    const validTypes = ["image/jpeg", "image/png", "image/webp", "application/pdf"];

    if (!validTypes.includes(file.type)) {
      setError("Choose a JPG, PNG, WEBP or PDF soil report.");
      event.target.value = "";
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("Report size must be 10 MB or smaller.");
      event.target.value = "";
      return;
    }

    setError("");
    setReport(file);
  }

  async function analyse() {
    setError("");
    setResult(null);

    const enteredValues = Object.fromEntries(
      Object.entries(values)
        .filter(([, value]) => value.trim() !== "")
        .map(([key, value]) => [key, Number(value)])
    );

    if (Object.keys(enteredValues).length === 0) {
      setError("Enter at least one soil-test measurement.");
      return;
    }

    if (Object.values(enteredValues).some((value) => !Number.isFinite(value))) {
      setError("Please enter valid numeric soil-test values.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/soil/analyse`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(enteredValues),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Soil analysis failed. Check your inputs."
        );
      }

      setResult(data);
    } catch (err) {
      setError(err.message || "Unable to connect to the soil-analysis service.");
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

      <main className="section module-page">
        <p className="eyebrow">MODULE 02 · SOIL HEALTH</p>
        <h1>Soil Intelligence</h1>
        <p className="section-copy">
          Enter measurements from a soil laboratory report to review
          preliminary soil observations for chilli cultivation.
        </p>

        <div className="soil-workspace">
          <section className="module-card soil-input-card">
            <h2>Soil-test measurements</h2>
            <p className="module-description">
              Enter values as shown in your lab report. Leave unavailable
              measurements blank.
            </p>

            <div className="soil-fields">
              {fields.map((field) => (
                <label className="soil-field" key={field.name}>
                  <span>{field.label}</span>
                  <span className="soil-input-wrap">
                    <input
                      type="number"
                      name={field.name}
                      min={field.min}
                      max={field.max}
                      step={field.step}
                      placeholder={field.placeholder}
                      value={values[field.name]}
                      onChange={updateValue}
                    />
                    <span>{field.unit}</span>
                  </span>
                </label>
              ))}
            </div>

            <button
              className="primary-button soil-analyse-button"
              type="button"
              onClick={analyse}
              disabled={loading || !apiReady}
            >
              {loading ? "Analysing..." : !apiReady ? "Backend unavailable" : "Analyse soil values →"}
            </button>

            {!apiReady && (
              <p className="prediction-progress">
                Start the FastAPI backend and refresh this page.
              </p>
            )}

            <p className="prediction-notice">
              NPK units must match your laboratory report. This first version
              records NPK values but does not classify them without a suitable
              local reference.
            </p>
          </section>

          <section className="module-card soil-report-card">
            <h2>Upload a soil report</h2>
            <p className="module-description">
              Select a report to keep it visible while you manually enter its
              measurements.
            </p>

            <label className="drop-zone soil-report-drop" htmlFor="soil-report">
              <span className="upload-symbol">↑</span>
              <strong>Select a soil-test report</strong>
              <span>JPG · PNG · WEBP · PDF · Maximum 10 MB</span>
              <span className="browse-label">Browse reports</span>
              <input
                id="soil-report"
                type="file"
                accept="image/jpeg,image/png,image/webp,application/pdf"
                onChange={selectReport}
              />
            </label>

            {report && (
              <div className="soil-report-preview">
                {report.type === "application/pdf" ? (
                  <div className="soil-pdf-label">PDF report selected</div>
                ) : (
                  <img src={reportUrl} alt="Selected soil-test report" />
                )}
                <p>{report.name}</p>
                <button
                  className="remove-button"
                  type="button"
                  onClick={() => setReport(null)}
                >
                  Remove report
                </button>
              </div>
            )}

            <p className="prediction-notice">
              Report text is not automatically extracted. Copy the values
              from the report into the form, and verify units before analysis.
            </p>
          </section>
        </div>

        {error && <p className="upload-error" role="alert">{error}</p>}

        {result && (
          <section className="module-card soil-results" aria-live="polite">
            <p className="eyebrow">SOIL ANALYSIS REPORT</p>
            <h2>Your soil results explained</h2>
            <p className="module-description">
              Each result explains what the measurement means and, where the
              available evidence supports it, what you can do next.
            </p>

            <div className="soil-observations">
              {result.observations.length === 0 ? (
                <p>No measurements were returned. Please check the input.</p>
              ) : (
                result.observations.map((item) => (
                  <article className="soil-observation" key={item.parameter}>
                    <div className="soil-observation-top">
                      <strong>{item.parameter}</strong>
                      <span>
                        {item.value}
                        {item.unit ? ` ${item.unit}` : ""}
                      </span>
                    </div>
                    <span className="soil-status-label">
                      {(item.status || "information").replaceAll("-", " ")}
                    </span>

                    <div className="soil-explanation">
                      <h4>What this means</h4>
                      <p>
                        {item.finding || item.message ||
                          "This measurement was recorded, but an interpretation is not available yet."}
                      </p>
                    </div>

                    {item.possible_impact && (
                      <div className="soil-explanation">
                        <h4>Possible impact</h4>
                        <p>{item.possible_impact}</p>
                      </div>
                    )}

                    {item.recommended_solution && (
                      <div className="soil-explanation">
                        <h4>Recommended next step</h4>
                        <p>{item.recommended_solution}</p>
                      </div>
                    )}

                    {item.reason && (
                      <div className="soil-explanation">
                        <h4>Why this matters</h4>
                        <p>{item.reason}</p>
                      </div>
                    )}
                  </article>
                ))
              )}
            </div>

            {result.missing_parameters.length > 0 && (
              <div className="soil-missing">
                <strong>Measurements not provided</strong>
                <p>{result.missing_parameters.join(", ")}</p>
              </div>
            )}

            <h3>Next steps</h3>
            <ul>
              {result.recommendations.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>

            <p className="prediction-notice">{result.notice}</p>
          </section>
        )}
      </main>

      <footer className="footer">
        <Link className="footer-brand" to="/">VayalNex <span>AI</span></Link>
        <p>Soil Intelligence · Preliminary rule-based prototype</p>
      </footer>
    </div>
  );
}
