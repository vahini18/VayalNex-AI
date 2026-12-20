import { useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

export default function CultivationHarvest() {
  const [sowingDate, setSowingDate] = useState("2026-12-20");
  const [varietyType, setVarietyType] = useState("green");
  const [soilSummary, setSoilSummary] = useState("");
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

  return (
    <div style={{ maxWidth: "960px", margin: "0 auto", padding: "2rem 1rem" }}>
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
        Explore crop-stage guidance and plan harvest activities for chilli cultivation.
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
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: "1rem",
            marginBottom: "1rem",
          }}
        >
          <div>
            <label
              htmlFor="sowing-date"
              style={{ display: "block", fontSize: "0.875rem", fontWeight: 600, marginBottom: "0.35rem" }}
            >
              Sowing date
            </label>
            <input
              id="sowing-date"
              type="date"
              required
              value={sowingDate}
              onChange={(e) => setSowingDate(e.target.value)}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "8px",
                border: "1px solid #d1d5db",
                fontSize: "0.95rem",
              }}
            />
          </div>

          <div>
            <label
              htmlFor="variety-type"
              style={{ display: "block", fontSize: "0.875rem", fontWeight: 600, marginBottom: "0.35rem" }}
            >
              Chilli type
            </label>
            <select
              id="variety-type"
              value={varietyType}
              onChange={(e) => setVarietyType(e.target.value)}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "8px",
                border: "1px solid #d1d5db",
                fontSize: "0.95rem",
                background: "#fff",
              }}
            >
              <option value="green">Green chilli (fresh harvest)</option>
              <option value="dry">Dry chilli (red ripening)</option>
            </select>
          </div>
        </div>

        <div style={{ marginBottom: "1.25rem" }}>
          <label
            htmlFor="soil-summary"
            style={{ display: "block", fontSize: "0.875rem", fontWeight: 600, marginBottom: "0.35rem" }}
          >
            Soil status note (optional)
          </label>
          <input
            id="soil-summary"
            type="text"
            placeholder="e.g., pH 5.2 (low acidic), OC 0.07% (low)"
            value={soilSummary}
            onChange={(e) => setSoilSummary(e.target.value)}
            style={{
              width: "100%",
              padding: "0.6rem 0.75rem",
              borderRadius: "8px",
              border: "1px solid #d1d5db",
              fontSize: "0.95rem",
            }}
          />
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
          {/* Current Stage Card */}
          <div
            style={{
              background: "#f0fdf4",
              border: "1px solid #bbf7d0",
              borderRadius: "16px",
              padding: "1.5rem",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
              <span
                style={{
                  fontSize: "0.75rem",
                  fontWeight: 700,
                  color: "#166534",
                  textTransform: "uppercase",
                }}
              >
                Current stage · Day {plan.days_since_sowing}
              </span>
              <span
                style={{
                  fontSize: "0.8rem",
                  background: "#dcfce7",
                  color: "#14532d",
                  padding: "0.2rem 0.65rem",
                  borderRadius: "999px",
                  fontWeight: 600,
                }}
              >
                {plan.variety_type === "green" ? "Green chilli" : "Dry chilli"}
              </span>
            </div>

            <h2 style={{ fontSize: "1.5rem", color: "#14532d", margin: "0.4rem 0" }}>
              {plan.current_stage.name}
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

          {/* 5-Stage Timeline */}
          <div
            style={{
              background: "#ffffff",
              border: "1px solid #e5e7eb",
              borderRadius: "16px",
              padding: "1.5rem",
            }}
          >
            <h2 style={{ fontSize: "1.15rem", color: "#111827", marginBottom: "1rem" }}>
              Crop-stage timeline
            </h2>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
                gap: "0.75rem",
              }}
            >
              {plan.timeline.map((stage) => (
                <div
                  key={stage.stage_id}
                  style={{
                    padding: "0.85rem",
                    borderRadius: "10px",
                    border: stage.is_current ? "2px solid #1b4332" : "1px solid #e5e7eb",
                    background: stage.is_current ? "#ecfdf5" : "#f9fafb",
                  }}
                >
                  <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#4b5563" }}>
                    {stage.day_range}
                  </div>
                  <div
                    style={{
                      fontSize: "0.9rem",
                      fontWeight: stage.is_current ? 700 : 500,
                      color: stage.is_current ? "#1b4332" : "#374151",
                      marginTop: "0.25rem",
                    }}
                  >
                    {stage.name}
                  </div>
                </div>
              ))}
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