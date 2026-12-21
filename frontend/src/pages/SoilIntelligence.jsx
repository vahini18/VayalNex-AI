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

// ---------- Upgrade #4: SoilGrids regional profile (constants) ----------
const STATES = ["Tamil Nadu", "Andhra Pradesh", "Karnataka", "Telangana", "Maharashtra"];

// All 38 districts of Tamil Nadu (matches TN_DISTRICTS in backend/weather_agent.py)
const TN_DISTRICTS = [
  "Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore",
  "Dharmapuri", "Dindigul", "Erode", "Kallakurichi", "Kanchipuram",
  "Kanyakumari", "Karur", "Krishnagiri", "Madurai", "Mayiladuthurai",
  "Nagapattinam", "Namakkal", "Nilgiris", "Perambalur", "Pudukkottai",
  "Ramanathapuram", "Ranipet", "Salem", "Sivaganga", "Tenkasi",
  "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli", "Tirunelveli",
  "Tirupathur", "Tiruppur", "Tiruvallur", "Tiruvannamalai", "Tiruvarur",
  "Vellore", "Viluppuram", "Virudhunagar",
];

const DEPTHS = [
  { value: "0-5cm", label: "0–5 cm (topsoil)" },
  { value: "5-15cm", label: "5–15 cm" },
  { value: "15-30cm", label: "15–30 cm" },
];

// value is sent to the backend; label is what the farmer sees.
const LANGUAGES = [
  { value: "English", label: "English" },
  { value: "Tamil", label: "தமிழ்" },
  { value: "Telugu", label: "తెలుగు" },
  { value: "Kannada", label: "ಕನ್ನಡ" },
  { value: "Marathi", label: "मराठी" },
];

// Badge colours are driven by the ENGLISH enum returned by the backend.
const SUITABILITY_STYLE = {
  good: { label: "Good for chilli", bg: "#dcfce7", fg: "#166534" },
  fair: { label: "Fair for chilli", bg: "#fef3c7", fg: "#92400e" },
  challenging: { label: "Challenging for chilli", bg: "#fee2e2", fg: "#991b1b" },
};

const fmt = (v, unit = "") => (v === null || v === undefined ? "n/a" : `${v}${unit}`);
const sgLabel = { display: "flex", flexDirection: "column", gap: 4, fontSize: 14, fontWeight: 600 };
const sgInput = { padding: "8px 10px", borderRadius: 8, border: "1px solid #d1d5db", fontSize: 14, fontWeight: 400 };

// Panel that shows the SoilGrids estimate, metric cards and the optional AI explanation.
function SoilGridsResult({ data, onPrefill, prefillMsg }) {
  if (data.status !== "ok") {
    return (
      <div style={{ background: "#fef3c7", color: "#92400e", border: "1px solid #fcd34d",
                    borderRadius: 10, padding: "10px 14px", fontSize: 14, marginTop: 16 }}>
        <strong>● SOILGRIDS ESTIMATE UNAVAILABLE</strong>
        <div>{data.message}</div>
        <div>You can still enter your lab values in the form below.</div>
      </div>
    );
  }

  const p = data.properties;
  const loc = data.location;
  const metrics = [
    { name: "Soil pH (estimate)", value: fmt(p.ph) },
    { name: "Organic carbon", value: p.organic_carbon_percent == null ? "n/a" : `${p.organic_carbon_percent}% (${fmt(p.organic_carbon_g_per_kg)} g/kg)` },
    { name: "Total nitrogen", value: fmt(p.total_nitrogen_g_per_kg, " g/kg") },
    { name: "Clay", value: fmt(p.clay_percent, "%") },
    { name: "Sand", value: fmt(p.sand_percent, "%") },
    { name: "Silt", value: fmt(p.silt_percent, "%") },
    { name: "CEC", value: fmt(p.cec_cmolc_per_kg, " cmol(c)/kg") },
    { name: "Texture class", value: data.texture_class || "n/a" },
  ];
  const canPrefill = data.prefill && (data.prefill.ph != null || data.prefill.organic_carbon_percent != null);
  const ai = data.ai_summary;
  const suit = ai && ai.status === "ok" ? (SUITABILITY_STYLE[ai.suitability_level] || SUITABILITY_STYLE.fair) : null;

  return (
    <div style={{ marginTop: 16 }}>
      {/* Live badge: always says ESTIMATE, never "lab" */}
      <div style={{ background: "#dcfce7", color: "#166534", border: "1px solid #86efac",
                    borderRadius: 10, padding: "10px 14px", fontSize: 14 }}>
        <strong>● LIVE – ISRIC SoilGrids (Estimate)</strong>
        <div>
          Location: {loc.place}{loc.district ? ` (${loc.district} district)` : ""}, {loc.state} ({loc.lat}, {loc.lon}) · Depth: {data.depth}
        </div>
        <div>
          Fetched at: {new Date(data.fetched_at).toLocaleString()}{data.cached ? " · served from cache" : ""}
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12, marginTop: 12 }}>
        {metrics.map((m) => (
          <div key={m.name} style={{ border: "1px solid #e5e7eb", borderRadius: 10, padding: 12, background: "#f9fafb" }}>
            <div style={{ fontSize: 12, color: "#4b5563" }}>{m.name}</div>
            <div style={{ fontSize: 17, fontWeight: 700 }}>{m.value}</div>
          </div>
        ))}
      </div>

      <p className="prediction-notice">{data.notice}</p>

      {canPrefill && (
        <div>
          <button className="primary-button" type="button" onClick={onPrefill}>
            Use estimated pH &amp; organic carbon in the form below ↓
          </button>
          <p className="prediction-notice" style={{ marginTop: 6 }}>
            Only pH and organic carbon are copied (same units as the form). Nitrogen is not copied:
            total nitrogen is not the same as available nitrogen in kg/ha.
          </p>
          {prefillMsg && <p className="prediction-progress">{prefillMsg}</p>}
        </div>
      )}

      {ai && ai.status !== "ok" && (
        <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16, marginTop: 12 }}>
          <strong>Gemini AI explanation unavailable</strong>
          <p style={{ margin: "6px 0 0", fontSize: 14 }}>{ai.message}</p>
        </div>
      )}

      {ai && ai.status === "ok" && (
        <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16, marginTop: 12, background: "#fff" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <h3 style={{ margin: 0 }}>Gemini AI explanation</h3>
            <span style={{ background: suit.bg, color: suit.fg, padding: "4px 12px", borderRadius: 999, fontWeight: 700, fontSize: 13 }}>
              {suit.label}
            </span>
          </div>
          <p>{ai.profile_summary}</p>
          <h4 style={{ marginBottom: 4 }}>Suitability for chilli</h4>
          <p style={{ margin: 0 }}>{ai.chilli_suitability}</p>
          <h4 style={{ marginBottom: 4 }}>General soil-management tips</h4>
          <ul style={{ margin: 0, paddingLeft: 20 }}>
            {ai.soil_management_tips.map((t, i) => <li key={i}>{t}</li>)}
          </ul>
          <h4 style={{ marginBottom: 4 }}>Before you act</h4>
          <p style={{ margin: 0 }}>{ai.lab_test_reminder}</p>
          <p style={{ fontSize: 12, color: "#4b5563", marginBottom: 0 }}>Generated by {ai.model}.</p>
        </div>
      )}
    </div>
  );
}

export default function SoilIntelligence() {
  const [values, setValues] = useState(initialValues);
  const [report, setReport] = useState(null);
  const [reportUrl, setReportUrl] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [apiReady, setApiReady] = useState(false);

  // Optional Gemini AI explanation for manual soil report + OCR reader
  const [reportAi, setReportAi] = useState(false);
  const [reportLanguage, setReportLanguage] = useState("English");
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrMsg, setOcrMsg] = useState("");
  const [ocrResult, setOcrResult] = useState(null);

  // SoilGrids regional profile (Upgrade #4)
  const [sgState, setSgState] = useState(STATES[0]);
  const [sgDistrict, setSgDistrict] = useState("Ramanathapuram");
  const [sgDepth, setSgDepth] = useState("0-5cm");
  const [sgAi, setSgAi] = useState(false);
  const [sgLanguage, setSgLanguage] = useState("English");
  const [sgLoading, setSgLoading] = useState(false);
  const [sgError, setSgError] = useState("");
  const [sgResult, setSgResult] = useState(null);
  const [prefillMsg, setPrefillMsg] = useState("");
  const [prefilled, setPrefilled] = useState(false);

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
    // Once the farmer types their own pH / organic carbon, the "estimate" note no longer applies.
    if (name === "ph" || name === "organic_carbon_percent") setPrefilled(false);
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
    setOcrMsg("");
    setOcrResult(null);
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
        body: JSON.stringify({
          ...enteredValues,
          include_ai_summary: reportAi,
          language: reportLanguage,
        }),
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

  // ---------- Upgrade #4: fetch the SoilGrids regional estimate ----------
  async function fetchSoilGrids() {
    if (sgLoading) return;
    setSgLoading(true);
    setSgError("");
    setSgResult(null);
    setPrefillMsg("");

    try {
      const response = await fetch(`${API_URL}/api/soil/soilgrids-profile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          state: sgState,
          district: sgState === "Tamil Nadu" ? sgDistrict : null,
          depth: sgDepth,
          include_ai_summary: sgAi,
          language: sgLanguage,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "Could not fetch the soil profile.");
      }
      setSgResult(data); // may be {status:"unavailable", message} - SoilGridsResult handles it
    } catch (err) {
      setSgError(err.message || "Unable to contact the backend.");
    } finally {
      setSgLoading(false);
    }
  }

  // Copy ONLY pH and organic carbon (same units as the manual form) into the form.
  function applyPrefill() {
    const pre = sgResult?.prefill || {};
    const next = {};
    if (pre.ph != null) next.ph = String(pre.ph);
    if (pre.organic_carbon_percent != null) next.organic_carbon_percent = String(pre.organic_carbon_percent);

    if (Object.keys(next).length === 0) {
      setPrefillMsg("No pH or organic carbon estimate is available to copy.");
      return;
    }
    setValues((previous) => ({ ...previous, ...next }));
    setPrefilled(true);
    setPrefillMsg("Copied into the form below. Replace these with your lab values when you have them.");
  }

  // Read uploaded soil report (image or PDF) using Gemini, auto-fill form & show explanation.
  async function readReportWithGemini() {
    if (!report || ocrLoading) return;
    setOcrLoading(true);
    setOcrMsg("");
    setOcrResult(null);
    setError("");

    try {
      const formData = new FormData();
      formData.append("file", report);
      formData.append("language", reportLanguage);

      const response = await fetch(`${API_URL}/api/soil/read-report`, {
        method: "POST",
        body: formData,
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "Could not read the report.");
      }

      setOcrResult(data);

      if (data.status === "ok" && data.extracted) {
        const updates = {};
        for (const [key, val] of Object.entries(data.extracted)) {
          if (val !== null && val !== undefined) {
            updates[key] = String(val);
          }
        }
        const count = Object.keys(updates).length;
        if (count > 0) {
          setValues((previous) => ({ ...previous, ...updates }));
          setOcrMsg(`Extracted ${count} value(s) into the form. Verify them against your paper report before clicking Analyse.`);
        } else {
          setOcrMsg("No matching numeric values were clearly readable. Please enter them manually.");
        }
      }
    } catch (err) {
      setError(err.message || "Unable to read the report right now.");
    } finally {
      setOcrLoading(false);
    }
  }

  const reportAiData = result?.ai_summary;
  const reportSuit =
    reportAiData && reportAiData.status === "ok"
      ? SUITABILITY_STYLE[reportAiData.suitability_level] || SUITABILITY_STYLE.fair
      : null;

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

        {/* ---------- Upgrade #4: optional regional soil profile (SoilGrids) ---------- */}
        <section className="module-card" style={{ marginBottom: 24 }}>
          <p className="eyebrow">OPTIONAL · REGIONAL BASELINE</p>
          <h2>Fetch regional soil profile (SoilGrids)</h2>
          <p className="module-description">
            No soil report yet? Get a satellite/modelled estimate for your area. It is a regional
            baseline, not a lab test of your field.
          </p>

          <div style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "flex-end", margin: "12px 0" }}>
            <label style={sgLabel}>State
              <select style={sgInput} value={sgState} onChange={(e) => setSgState(e.target.value)}>
                {STATES.map((s) => <option key={s}>{s}</option>)}
              </select>
            </label>
            {sgState === "Tamil Nadu" && (
              <label style={sgLabel}>District
                <select style={sgInput} value={sgDistrict} onChange={(e) => setSgDistrict(e.target.value)}>
                  {TN_DISTRICTS.map((d) => <option key={d}>{d}</option>)}
                </select>
              </label>
            )}
            <label style={sgLabel}>Depth
              <select style={sgInput} value={sgDepth} onChange={(e) => setSgDepth(e.target.value)}>
                {DEPTHS.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
              </select>
            </label>
            <label style={{ ...sgLabel, flexDirection: "row", alignItems: "center", gap: 8, fontWeight: 500 }}>
              <input type="checkbox" checked={sgAi} onChange={(e) => setSgAi(e.target.checked)} />
              Add Gemini explanation
            </label>
            {sgAi && (
              <label style={sgLabel}>Language
                <select style={sgInput} value={sgLanguage} onChange={(e) => setSgLanguage(e.target.value)}>
                  {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                </select>
              </label>
            )}
            <button className="primary-button" type="button" onClick={fetchSoilGrids} disabled={sgLoading || !apiReady}>
              {sgLoading ? "Fetching (can take up to a minute)…" : !apiReady ? "Backend unavailable" : "Fetch Regional Soil Profile (SoilGrids) →"}
            </button>
          </div>

          {sgError && <p className="upload-error" role="alert">{sgError}</p>}
          {sgResult && <SoilGridsResult data={sgResult} onPrefill={applyPrefill} prefillMsg={prefillMsg} />}
        </section>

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

            {prefilled && (
              <p className="prediction-notice">
                pH and organic carbon above were pre-filled from SoilGrids regional estimates
                (not lab values). Replace them with your soil-test report values for accurate results.
              </p>
            )}

            <div style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "center", marginTop: 14 }}>
              <label style={{ ...sgLabel, flexDirection: "row", alignItems: "center", gap: 8, fontWeight: 500 }}>
                <input
                  type="checkbox"
                  checked={reportAi}
                  onChange={(e) => setReportAi(e.target.checked)}
                />
                Add Gemini explanation
              </label>
              {reportAi && (
                <label style={{ ...sgLabel, flexDirection: "row", alignItems: "center", gap: 8 }}>
                  Language
                  <select
                    style={sgInput}
                    value={reportLanguage}
                    onChange={(e) => setReportLanguage(e.target.value)}
                  >
                    {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                  </select>
                </label>
              )}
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
              Upload a JPG, PNG, WEBP, or PDF lab report to auto-fill the form
              and get a plain-language AI explanation.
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
                  onClick={() => {
                    setReport(null);
                    setOcrMsg("");
                    setOcrResult(null);
                  }}
                >
                  Remove report
                </button>
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center", marginTop: 10 }}>
                  <select
                    style={sgInput}
                    value={reportLanguage}
                    onChange={(e) => setReportLanguage(e.target.value)}
                  >
                    {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                  </select>
                  <button
                    className="primary-button"
                    type="button"
                    onClick={readReportWithGemini}
                    disabled={ocrLoading || !apiReady}
                  >
                    {ocrLoading ? "Reading report…" : "Read & Explain with Gemini →"}
                  </button>
                </div>
                {ocrMsg && <p className="prediction-progress" style={{ marginTop: 8 }}>{ocrMsg}</p>}
              </div>
            )}

            {ocrResult && ocrResult.status !== "ok" && (
              <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 14, marginTop: 12 }}>
                <strong>Could not read report</strong>
                <p style={{ margin: "6px 0 0", fontSize: 14 }}>{ocrResult.message}</p>
              </div>
            )}

            {ocrResult && ocrResult.status === "ok" && (() => {
              const s = SUITABILITY_STYLE[ocrResult.suitability_level] || SUITABILITY_STYLE.fair;
              return (
                <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16, marginTop: 12, background: "#fff" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                    <h3 style={{ margin: 0 }}>AI report explanation</h3>
                    <span style={{ background: s.bg, color: s.fg, padding: "4px 12px", borderRadius: 999, fontWeight: 700, fontSize: 13 }}>
                      {s.label}
                    </span>
                  </div>
                  <p>{ocrResult.report_summary}</p>
                  <h4 style={{ marginBottom: 4 }}>Suitability for chilli</h4>
                  <p style={{ margin: 0 }}>{ocrResult.chilli_suitability}</p>
                  <h4 style={{ marginBottom: 4 }}>Recommended action steps</h4>
                  <ul style={{ margin: 0, paddingLeft: 20 }}>
                    {ocrResult.action_steps.map((step, i) => <li key={i}>{step}</li>)}
                  </ul>
                  <h4 style={{ marginBottom: 4 }}>Before you act</h4>
                  <p style={{ margin: 0 }}>{ocrResult.officer_reminder}</p>
                  <p style={{ fontSize: 12, color: "#4b5563", marginBottom: 0 }}>
                    Generated by {ocrResult.model}. Always verify extracted numbers against your original report.
                  </p>
                </div>
              );
            })()}

            <p className="prediction-notice">
              Always verify extracted numbers and units against your original
              laboratory report before running the analysis.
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

            {reportAiData && reportAiData.status !== "ok" && (
              <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16, marginTop: 16 }}>
                <strong>Gemini AI explanation unavailable</strong>
                <p style={{ margin: "6px 0 0", fontSize: 14 }}>{reportAiData.message}</p>
              </div>
            )}

            {reportAiData && reportAiData.status === "ok" && (
              <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16, marginTop: 16, background: "#fff" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <h3 style={{ margin: 0 }}>Gemini AI explanation</h3>
                  <span style={{ background: reportSuit.bg, color: reportSuit.fg, padding: "4px 12px", borderRadius: 999, fontWeight: 700, fontSize: 13 }}>
                    {reportSuit.label}
                  </span>
                </div>
                <p>{reportAiData.report_summary}</p>
                <h4 style={{ marginBottom: 4 }}>Suitability for chilli</h4>
                <p style={{ margin: 0 }}>{reportAiData.chilli_suitability}</p>
                <h4 style={{ marginBottom: 4 }}>Recommended action steps</h4>
                <ul style={{ margin: 0, paddingLeft: 20 }}>
                  {reportAiData.action_steps.map((s, i) => <li key={i}>{s}</li>)}
                </ul>
                <h4 style={{ marginBottom: 4 }}>Before you act</h4>
                <p style={{ margin: 0 }}>{reportAiData.officer_reminder}</p>
                <p style={{ fontSize: 12, color: "#4b5563", marginBottom: 0 }}>
                  Generated by {reportAiData.model}.
                </p>
              </div>
            )}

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