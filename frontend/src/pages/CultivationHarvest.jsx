import { useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

const STATES = ["Tamil Nadu", "Andhra Pradesh", "Karnataka", "Telangana", "Maharashtra"];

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

const LANGUAGES = [
  { value: "English", label: "English" },
  { value: "Tamil", label: "தமிழ்" },
  { value: "Telugu", label: "తెలుగు" },
  { value: "Kannada", label: "ಕನ್ನಡ" },
  { value: "Marathi", label: "मराठी" },
];

const STAGE_META = {
  pre_sowing: { icon: "🛠️", intensity: "Medium", color: "#64748b", bg: "#f1f5f9" },
  nursery: { icon: "🌱", intensity: "High", color: "#059669", bg: "#ecfdf5" },
  vegetative: { icon: "🌿", intensity: "Medium", color: "#16a34a", bg: "#f0fdf4" },
  flowering: { icon: "🌼", intensity: "High", color: "#d97706", bg: "#fffbeb" },
  fruiting: { icon: "🌶️", intensity: "High", color: "#dc2626", bg: "#fef2f2" },
  harvest: { icon: "🧺", intensity: "Medium", color: "#7c3aed", bg: "#f5f3ff" },
};

const PRIORITY_STYLE = {
  low: { label: "Low priority care", bg: "#dcfce7", fg: "#166534" },
  medium: { label: "Medium priority care", bg: "#fef3c7", fg: "#92400e" },
  high: { label: "High priority care", bg: "#fee2e2", fg: "#991b1b" },
};

const inputStyle = {
  width: "100%",
  padding: "0.6rem 0.75rem",
  borderRadius: "8px",
  border: "1px solid #d1d5db",
  fontSize: "0.95rem",
  background: "#fff",
};

const labelStyle = {
  display: "block",
  fontSize: "0.875rem",
  fontWeight: 600,
  marginBottom: "0.35rem",
};

export default function CultivationHarvest() {
  const [sowingDate, setSowingDate] = useState("2026-12-20");
  const [varietyType, setVarietyType] = useState("green");
  const [soilSummary, setSoilSummary] = useState("");
  const [stateName, setStateName] = useState(STATES[0]);
  const [district, setDistrict] = useState("Coimbatore");
  const [includeAi, setIncludeAi] = useState(true);
  const [language, setLanguage] = useState("English");

  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleGeneratePlan(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setPlan(null);

    try {
      const response = await fetch(`${API_BASE}/api/cultivation/plan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sowing_date: sowingDate,
          variety_type: varietyType,
          soil_status_summary: soilSummary.trim() || null,
          state: stateName,
          district: stateName === "Tamil Nadu" ? district : null,
          include_ai_summary: includeAi,
          language,
        }),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || "Could not generate cultivation plan.");
      }

      const data = await response.json();
      setPlan(data);
    } catch (err) {
      setError(
        err.message || "Unable to reach the backend. Make sure FastAPI is running on port 8000."
      );
    } finally {
      setLoading(false);
    }
  }

  const maxDays = plan?.variety_type === "dry" ? 135 : 95;
  const clampedDays = plan ? Math.max(0, Math.min(plan.days_since_sowing, maxDays)) : 0;
  const progressPct = plan ? Math.round((clampedDays / maxDays) * 100) : 0;
  const currentMeta = plan
    ? STAGE_META[plan.current_stage.stage_id] || STAGE_META.nursery
    : STAGE_META.nursery;
  const currentTimelineIdx = plan
    ? plan.timeline.findIndex((s) => s.is_current)
    : -1;
  const ai = plan?.ai_summary;
  const priorityStyle =
    ai && ai.status === "ok"
      ? PRIORITY_STYLE[ai.care_priority] || PRIORITY_STYLE.medium
      : null;

  return (
    <div style={{ maxWidth: "1000px", margin: "0 auto", padding: "2rem 1rem" }}>
      <p
        style={{
          fontSize: "0.75rem",
          fontWeight: 700,
          letterSpacing: "0.08em",
          color: "#2d6a4f",
          textTransform: "uppercase",
          marginBottom: "0.5rem",
        }}
      >
        Module 03 · Crop Planning
      </p>
      <h1 style={{ fontSize: "2.25rem", color: "#1b4332", marginBottom: "0.5rem" }}>
        Cultivation &amp; Harvest
      </h1>
      <p style={{ color: "#4b5563", marginBottom: "2rem" }}>
        Track your chilli lifecycle visually with stage-by-stage guidance, harvest windows,
        and optional multilingual Gemini AI advice enriched with live weather.
      </p>

      {/* Input Form */}
      <form
        onSubmit={handleGeneratePlan}
        style={{
          background: "#ffffff",
          border: "1px solid #e5e7eb",
          borderRadius: "16px",
          padding: "1.5rem",
          marginBottom: "2rem",
        }}
      >
        <h2 style={{ fontSize: "1.15rem", color: "#111827", marginBottom: "1rem" }}>
          Enter crop details
        </h2>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
            gap: "1rem",
            marginBottom: "1rem",
          }}
        >
          <div>
            <label htmlFor="sowing-date" style={labelStyle}>
              Sowing date
            </label>
            <input
              id="sowing-date"
              type="date"
              required
              value={sowingDate}
              onChange={(e) => setSowingDate(e.target.value)}
              style={inputStyle}
            />
          </div>

          <div>
            <label htmlFor="variety-type" style={labelStyle}>
              Chilli type
            </label>
            <select
              id="variety-type"
              value={varietyType}
              onChange={(e) => setVarietyType(e.target.value)}
              style={inputStyle}
            >
              <option value="green">Green chilli (fresh harvest)</option>
              <option value="dry">Dry chilli (red ripening)</option>
            </select>
          </div>

          <div>
            <label htmlFor="cult-state" style={labelStyle}>
              State
            </label>
            <select
              id="cult-state"
              value={stateName}
              onChange={(e) => setStateName(e.target.value)}
              style={inputStyle}
            >
              {STATES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>

          {stateName === "Tamil Nadu" && (
            <div>
              <label htmlFor="cult-district" style={labelStyle}>
                District
              </label>
              <select
                id="cult-district"
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                style={inputStyle}
              >
                {TN_DISTRICTS.map((d) => (
                  <option key={d}>{d}</option>
                ))}
              </select>
            </div>
          )}
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label htmlFor="soil-summary" style={labelStyle}>
            Soil status note (optional)
          </label>
          <input
            id="soil-summary"
            type="text"
            placeholder="e.g., pH 5.2 (low acidic), OC 0.07% (low)"
            value={soilSummary}
            onChange={(e) => setSoilSummary(e.target.value)}
            style={inputStyle}
          />
        </div>

        <div
          style={{
            display: "flex",
            gap: "1.25rem",
            flexWrap: "wrap",
            alignItems: "center",
            marginBottom: "1.25rem",
          }}
        >
          <label
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.5rem",
              fontSize: "0.9rem",
              fontWeight: 500,
              cursor: "pointer",
            }}
          >
            <input
              type="checkbox"
              checked={includeAi}
              onChange={(e) => setIncludeAi(e.target.checked)}
            />
            Add Gemini AI advisory (with live weather)
          </label>

          {includeAi && (
            <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.9rem", fontWeight: 600 }}>
              Language
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                style={{ ...inputStyle, width: "auto", padding: "0.4rem 0.65rem" }}
              >
                {LANGUAGES.map((l) => (
                  <option key={l.value} value={l.value}>
                    {l.label}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{
            background: "#1b4332",
            color: "#ffffff",
            border: "none",
            borderRadius: "8px",
            padding: "0.7rem 1.4rem",
            fontSize: "0.95rem",
            fontWeight: 600,
            cursor: loading ? "not-allowed" : "pointer",
            opacity: loading ? 0.7 : 1,
          }}
        >
          {loading ? "Generating plan..." : "Generate cultivation plan →"}
        </button>

        {error && (
          <p style={{ color: "#b91c1c", marginTop: "0.75rem", fontSize: "0.9rem" }}>
            {error}
          </p>
        )}
      </form>

      {/* Results */}
      {plan && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
          {/* Quick Snapshot Metrics */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
              gap: "1rem",
            }}
          >
            <div
              style={{
                background: currentMeta.bg,
                border: `1px solid ${currentMeta.color}40`,
                borderRadius: "14px",
                padding: "1rem 1.25rem",
              }}
            >
              <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#4b5563", textTransform: "uppercase" }}>
                Current Stage
              </div>
              <div style={{ fontSize: "1.15rem", fontWeight: 700, color: currentMeta.color, marginTop: "0.25rem" }}>
                {currentMeta.icon} {plan.current_stage.name}
              </div>
            </div>

            <div
              style={{
                background: "#f9fafb",
                border: "1px solid #e5e7eb",
                borderRadius: "14px",
                padding: "1rem 1.25rem",
              }}
            >
              <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#4b5563", textTransform: "uppercase" }}>
                Crop Age
              </div>
              <div style={{ fontSize: "1.15rem", fontWeight: 700, color: "#111827", marginTop: "0.25rem" }}>
                {plan.days_since_sowing < 0
                  ? `Starts in ${Math.abs(plan.days_since_sowing)} day(s)`
                  : `Day ${plan.days_since_sowing} of ~${maxDays}`}
              </div>
            </div>

            <div
              style={{
                background: "#f9fafb",
                border: "1px solid #e5e7eb",
                borderRadius: "14px",
                padding: "1rem 1.25rem",
              }}
            >
              <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#4b5563", textTransform: "uppercase" }}>
                Harvest Window
              </div>
              <div style={{ fontSize: "1rem", fontWeight: 700, color: "#1b4332", marginTop: "0.25rem" }}>
                {plan.harvest_plan.estimated_start_date} → {plan.harvest_plan.estimated_end_date}
              </div>
            </div>
          </div>

          {/* Visual Lifecycle Progress Bar */}
          <div
            style={{
              background: "#ffffff",
              border: "1px solid #e5e7eb",
              borderRadius: "16px",
              padding: "1.5rem",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
              <h2 style={{ fontSize: "1.1rem", color: "#111827", margin: 0 }}>
                Lifecycle Progress
              </h2>
              <span style={{ fontSize: "0.85rem", fontWeight: 700, color: "#1b4332" }}>
                {progressPct}% complete
              </span>
            </div>

            <div
              style={{
                width: "100%",
                height: "14px",
                background: "#e5e7eb",
                borderRadius: "999px",
                overflow: "hidden",
                marginBottom: "1.25rem",
              }}
            >
              <div
                style={{
                  width: `${progressPct}%`,
                  height: "100%",
                  background: "linear-gradient(90deg, #10b981, #1b4332)",
                  borderRadius: "999px",
                  transition: "width 0.4s ease",
                }}
              />
            </div>

            {/* 5-Stage Visual Cards */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
                gap: "0.75rem",
              }}
            >
              {plan.timeline.map((stage, idx) => {
                const meta = STAGE_META[stage.stage_id] || STAGE_META.nursery;
                const isDone = currentTimelineIdx > idx;
                return (
                  <div
                    key={stage.stage_id}
                    style={{
                      padding: "0.9rem",
                      borderRadius: "12px",
                      border: stage.is_current
                        ? `2px solid ${meta.color}`
                        : isDone
                        ? "1px solid #86efac"
                        : "1px solid #e5e7eb",
                      background: stage.is_current
                        ? meta.bg
                        : isDone
                        ? "#f0fdf4"
                        : "#f9fafb",
                      opacity: stage.is_current || isDone ? 1 : 0.78,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span style={{ fontSize: "1.35rem" }}>{meta.icon}</span>
                      <span
                        style={{
                          fontSize: "0.7rem",
                          fontWeight: 700,
                          padding: "2px 8px",
                          borderRadius: "999px",
                          background: stage.is_current ? meta.color : "#e5e7eb",
                          color: stage.is_current ? "#fff" : "#374151",
                        }}
                      >
                        {stage.is_current ? "NOW" : isDone ? "DONE" : meta.intensity}
                      </span>
                    </div>
                    <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#4b5563", marginTop: "0.5rem" }}>
                      {stage.day_range}
                    </div>
                    <div
                      style={{
                        fontSize: "0.9rem",
                        fontWeight: stage.is_current ? 700 : 600,
                        color: stage.is_current ? "#111827" : "#374151",
                        marginTop: "0.2rem",
                      }}
                    >
                      {stage.name}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Optional Gemini AI Advisory Card */}
          {ai && ai.status !== "ok" && (
            <div
              style={{
                border: "1px solid #fcd34d",
                background: "#fef3c7",
                color: "#92400e",
                borderRadius: "14px",
                padding: "1rem 1.25rem",
                fontSize: "0.9rem",
              }}
            >
              <strong>Gemini AI advisory unavailable</strong>
              <p style={{ margin: "0.25rem 0 0" }}>{ai.message}</p>
            </div>
          )}

          {ai && ai.status === "ok" && (
            <div
              style={{
                background: "#ffffff",
                border: "1px solid #d1d5db",
                borderRadius: "16px",
                padding: "1.5rem",
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: "0.5rem",
                  marginBottom: "0.75rem",
                }}
              >
                <h2 style={{ fontSize: "1.2rem", color: "#1b4332", margin: 0 }}>
                  🤖 Gemini AI Advisory
                </h2>
                <span
                  style={{
                    background: priorityStyle.bg,
                    color: priorityStyle.fg,
                    padding: "0.25rem 0.75rem",
                    borderRadius: "999px",
                    fontSize: "0.8rem",
                    fontWeight: 700,
                  }}
                >
                  {priorityStyle.label}
                </span>
              </div>

              <p style={{ color: "#1f2937", lineHeight: 1.6, marginBottom: "1rem" }}>
                {ai.stage_summary}
              </p>

              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
                  gap: "1rem",
                  marginBottom: "1rem",
                }}
              >
                <div>
                  <h3 style={{ fontSize: "0.95rem", color: "#166534", marginBottom: "0.35rem" }}>
                    This week's action plan
                  </h3>
                  <ul style={{ paddingLeft: "1.2rem", color: "#374151", lineHeight: 1.6, margin: 0 }}>
                    {ai.this_week_actions.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 style={{ fontSize: "0.95rem", color: "#9a3412", marginBottom: "0.35rem" }}>
                    Risk watch
                  </h3>
                  <ul style={{ paddingLeft: "1.2rem", color: "#374151", lineHeight: 1.6, margin: 0 }}>
                    {ai.risk_watch.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>

              <div style={{ background: "#f9fafb", borderRadius: "10px", padding: "0.85rem 1rem", marginBottom: "0.75rem" }}>
                <p style={{ margin: "0 0 0.4rem", fontSize: "0.9rem", color: "#374151" }}>
                  <strong>Weather tip:</strong> {ai.weather_tip}
                </p>
                <p style={{ margin: 0, fontSize: "0.9rem", color: "#374151" }}>
                  <strong>Harvest advice:</strong> {ai.harvest_advice}
                </p>
              </div>

              <p style={{ margin: "0 0 0.25rem", fontSize: "0.85rem", color: "#4b5563" }}>
                <strong>Before you act:</strong> {ai.officer_reminder}
              </p>
              <p style={{ margin: 0, fontSize: "0.75rem", color: "#6b7280" }}>
                Generated by {ai.model}.
              </p>
            </div>
          )}

          {/* Current Stage Checklist Card */}
          <div
            style={{
              background: "#f0fdf4",
              border: "1px solid #bbf7d0",
              borderRadius: "16px",
              padding: "1.5rem",
            }}
          >
            <h2 style={{ fontSize: "1.25rem", color: "#14532d", margin: "0 0 0.35rem" }}>
              {currentMeta.icon} {plan.current_stage.name} — Stage Checklist
            </h2>
            <p style={{ color: "#1f2937", marginBottom: "1rem" }}>{plan.current_stage.focus}</p>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
                gap: "1rem",
              }}
            >
              <div>
                <h3 style={{ fontSize: "0.95rem", color: "#166534", marginBottom: "0.4rem" }}>
                  Recommended checklist
                </h3>
                <ul style={{ paddingLeft: "1.2rem", color: "#374151", lineHeight: 1.6 }}>
                  {plan.current_stage.checklist.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 style={{ fontSize: "0.95rem", color: "#9a3412", marginBottom: "0.4rem" }}>
                  Watch out for (red flags)
                </h3>
                <ul style={{ paddingLeft: "1.2rem", color: "#374151", lineHeight: 1.6 }}>
                  {plan.current_stage.red_flags.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Harvest Plan Card */}
          <div
            style={{
              background: "#ffffff",
              border: "1px solid #e5e7eb",
              borderRadius: "16px",
              padding: "1.5rem",
            }}
          >
            <h2 style={{ fontSize: "1.15rem", color: "#111827", marginBottom: "0.5rem" }}>
              Estimated harvest window
            </h2>
            <p style={{ fontSize: "1.1rem", fontWeight: 700, color: "#1b4332", marginBottom: "0.75rem" }}>
              {plan.harvest_plan.estimated_start_date} &nbsp;to&nbsp; {plan.harvest_plan.estimated_end_date}
            </p>
            <h3 style={{ fontSize: "0.95rem", color: "#374151", marginBottom: "0.35rem" }}>
              Maturity indicators
            </h3>
            <ul style={{ paddingLeft: "1.2rem", color: "#4b5563", lineHeight: 1.6, marginBottom: "0.75rem" }}>
              {plan.harvest_plan.maturity_indicators.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
            <p style={{ fontSize: "0.9rem", color: "#374151" }}>
              <strong>Post-harvest tip:</strong> {plan.harvest_plan.post_harvest_tip}
            </p>
          </div>

          {/* Soil note + Notice */}
          <div style={{ fontSize: "0.85rem", color: "#6b7280", lineHeight: 1.5 }}>
            <p style={{ marginBottom: "0.35rem" }}>
              <strong>{plan.soil_integration_note}</strong>
            </p>
            <p>{plan.notice}</p>
          </div>
        </div>
      )}
    </div>
  );
}