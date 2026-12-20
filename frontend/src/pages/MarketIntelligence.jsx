import { useEffect, useState } from "react";
import LiveMarketAnalyst from "./LiveMarketAnalyst";
import LiveWeatherAdvisory from "./LiveWeatherAdvisory";

const API_BASE = "http://127.0.0.1:8000";

function ForecastChart({ data, unit }) {
  if (!data || data.length < 2) return null;

  const width = 760;
  const height = 260;
  const pad = { top: 24, right: 24, bottom: 38, left: 64 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const lows = data.map((d) => d.lower_bound);
  const highs = data.map((d) => d.upper_bound);
  const rawMin = Math.min(...lows);
  const rawMax = Math.max(...highs);
  const buffer = (rawMax - rawMin) * 0.15 || rawMax * 0.05 || 1;
  const minY = Math.max(0, rawMin - buffer);
  const maxY = rawMax + buffer;

  const xScale = (i) => pad.left + (i / (data.length - 1)) * innerW;
  const yScale = (val) => pad.top + innerH - ((val - minY) / (maxY - minY || 1)) * innerH;

  const bandPoints = [
    ...data.map((d, i) => `${xScale(i)},${yScale(d.upper_bound)}`),
    ...data
      .slice()
      .reverse()
      .map((d, i) => `${xScale(data.length - 1 - i)},${yScale(d.lower_bound)}`),
  ].join(" ");

  const expectedLine = data
    .map((d, i) => `${xScale(i)},${yScale(d.expected_price)}`)
    .join(" ");

  const yTicks = 4;
  const tickValues = Array.from({ length: yTicks + 1 }, (_, i) =>
    minY + (i / yTicks) * (maxY - minY)
  );

  return (
    <div style={{ width: "100%", overflowX: "auto" }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: "100%", height: "auto", display: "block" }}
        role="img"
        aria-label={`Price forecast chart in ${unit}`}
      >
        {tickValues.map((val, idx) => {
          const y = yScale(val);
          return (
            <g key={idx}>
              <line
                x1={pad.left}
                x2={width - pad.right}
                y1={y}
                y2={y}
                stroke="#e5e7eb"
                strokeDasharray="4 4"
              />
              <text
                x={pad.left - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#6b7280"
              >
                {val >= 1000 ? Math.round(val).toLocaleString("en-IN") : val.toFixed(1)}
              </text>
            </g>
          );
        })}

        <polygon points={bandPoints} fill="#bbf7d0" fillOpacity="0.55" />

        <polyline
          fill="none"
          stroke="#1b4332"
          strokeWidth="3"
          strokeLinejoin="round"
          strokeLinecap="round"
          points={expectedLine}
        />

        {data.map((d, i) => {
          const cx = xScale(i);
          const cy = yScale(d.expected_price);
          return (
            <g key={d.date}>
              <circle cx={cx} cy={cy} r="4.5" fill="#1b4332" stroke="#ffffff" strokeWidth="2" />
              <text
                x={cx}
                y={cy - 10}
                textAnchor="middle"
                fontSize="10.5"
                fontWeight="600"
                fill="#14532d"
              >
                {d.expected_price >= 1000
                  ? Math.round(d.expected_price).toLocaleString("en-IN")
                  : d.expected_price}
              </text>
              <text
                x={cx}
                y={height - 12}
                textAnchor="middle"
                fontSize="11"
                fill="#4b5563"
              >
                +{d.day_offset}d
              </text>
            </g>
          );
        })}
      </svg>

      <div
        style={{
          display: "flex",
          gap: "1.25rem",
          fontSize: "0.8rem",
          color: "#4b5563",
          marginTop: "0.5rem",
          justifyContent: "center",
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
          <span
            style={{
              width: "14px",
              height: "3px",
              background: "#1b4332",
              display: "inline-block",
              borderRadius: "2px",
            }}
          />
          Expected price ({unit})
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
          <span
            style={{
              width: "14px",
              height: "10px",
              background: "#bbf7d0",
              border: "1px solid #86efac",
              display: "inline-block",
              borderRadius: "2px",
            }}
          />
          Uncertainty band (low–high)
        </span>
      </div>
    </div>
  );
}

function BenchmarkForecast() {
  const [benchmarks, setBenchmarks] = useState({});
  const [varietyKey, setVarietyKey] = useState("green_tn_wholesale");
  const [horizonDays, setHorizonDays] = useState(30);
  const [customPrice, setCustomPrice] = useState("");
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API_BASE}/api/market/benchmarks`)
      .then((res) => res.json())
      .then((data) => setBenchmarks(data))
      .catch(() => {});
  }, []);

  async function handleForecast(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setForecast(null);

    try {
      const payload = {
        variety_key: varietyKey,
        horizon_days: Number(horizonDays),
      };
      if (customPrice.trim() !== "") {
        payload.custom_current_price = Number(customPrice);
      }

      const response = await fetch(`${API_BASE}/api/market/forecast`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || "Could not generate market forecast.");
      }

      const data = await response.json();
      setForecast(data);
    } catch (err) {
      setError(
        err.message || "Unable to reach the backend. Make sure FastAPI is running on port 8000."
      );
    } finally {
      setLoading(false);
    }
  }

  const trendBadge = {
    slightly_firm: { label: "Slightly Firm", bg: "#dcfce7", color: "#166534" },
    slightly_soft: { label: "Slightly Soft", bg: "#fee2e2", color: "#991b1b" },
    stable: { label: "Stable", bg: "#e0f2fe", color: "#075985" },
  };

  return (
    <div style={{ paddingTop: "0.5rem" }}>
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
        Module 04 · Market Intelligence
      </p>
      <h1 style={{ fontSize: "2.25rem", color: "#1b4332", marginBottom: "0.5rem" }}>
        Chilli Market Forecast
      </h1>
      <p style={{ color: "#4b5563", marginBottom: "2rem" }}>
        Explore 2026 mandi price benchmarks and indicative forecast bands before selling.
      </p>

      {/* Form */}
      <form
        onSubmit={handleForecast}
        style={{
          background: "#ffffff",
          border: "1px solid #e5e7eb",
          borderRadius: "16px",
          padding: "1.5rem",
          marginBottom: "2rem",
        }}
      >
        <h2 style={{ fontSize: "1.15rem", color: "#111827", marginBottom: "1rem" }}>
          Configure forecast scenario
        </h2>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: "1rem",
            marginBottom: "1.25rem",
          }}
        >
          <div>
            <label
              htmlFor="variety-key"
              style={{ display: "block", fontSize: "0.875rem", fontWeight: 600, marginBottom: "0.35rem" }}
            >
              Market &amp; variety
            </label>
            <select
              id="variety-key"
              value={varietyKey}
              onChange={(e) => setVarietyKey(e.target.value)}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "8px",
                border: "1px solid #d1d5db",
                fontSize: "0.95rem",
                background: "#fff",
              }}
            >
              <option value="green_tn_wholesale">Green Chilli (TN wholesale · ₹/kg)</option>
              <option value="dry_guntur_teja">Dry Red Chilli (Guntur Teja · ₹/quintal)</option>
              <option value="dry_byadgi">Dry Red Chilli (Byadgi · ₹/quintal)</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="horizon-days"
              style={{ display: "block", fontSize: "0.875rem", fontWeight: 600, marginBottom: "0.35rem" }}
            >
              Forecast horizon
            </label>
            <select
              id="horizon-days"
              value={horizonDays}
              onChange={(e) => setHorizonDays(Number(e.target.value))}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "8px",
                border: "1px solid #d1d5db",
                fontSize: "0.95rem",
                background: "#fff",
              }}
            >
              <option value={14}>Next 14 days</option>
              <option value={30}>Next 30 days</option>
              <option value={60}>Next 60 days</option>
              <option value={90}>Next 90 days</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="custom-price"
              style={{ display: "block", fontSize: "0.875rem", fontWeight: 600, marginBottom: "0.35rem" }}
            >
              Local mandi rate (optional)
            </label>
            <input
              id="custom-price"
              type="number"
              step="0.01"
              min="1"
              placeholder={
                benchmarks[varietyKey]
                  ? `Default: ${benchmarks[varietyKey].current_modal}`
                  : "Leave blank for benchmark"
              }
              value={customPrice}
              onChange={(e) => setCustomPrice(e.target.value)}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "8px",
                border: "1px solid #d1d5db",
                fontSize: "0.95rem",
              }}
            />
          </div>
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
          {loading ? "Calculating forecast..." : "Generate price forecast →"}
        </button>

        {error && (
          <p style={{ color: "#b91c1c", marginTop: "0.75rem", fontSize: "0.9rem" }}>
            {error}
          </p>
        )}
      </form>

      {/* Results */}
      {forecast && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
          {/* Summary Card */}
          <div
            style={{
              background: "#f0fdf4",
              border: "1px solid #bbf7d0",
              borderRadius: "16px",
              padding: "1.5rem",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
              <span style={{ fontSize: "0.85rem", fontWeight: 700, color: "#166534" }}>
                {forecast.market_label}
              </span>
              <span
                style={{
                  fontSize: "0.8rem",
                  fontWeight: 600,
                  padding: "0.2rem 0.7rem",
                  borderRadius: "999px",
                  background: trendBadge[forecast.trend_signal]?.bg || "#e5e7eb",
                  color: trendBadge[forecast.trend_signal]?.color || "#111827",
                }}
              >
                {trendBadge[forecast.trend_signal]?.label || forecast.trend_signal}
              </span>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
                gap: "1rem",
                margin: "1rem 0",
              }}
            >
              <div>
                <div style={{ fontSize: "0.75rem", color: "#4b5563" }}>Starting price</div>
                <div style={{ fontSize: "1.4rem", fontWeight: 700, color: "#14532d" }}>
                  {forecast.base_price} {forecast.unit}
                </div>
              </div>
              <div>
                <div style={{ fontSize: "0.75rem", color: "#4b5563" }}>2026 reference range</div>
                <div style={{ fontSize: "1.1rem", fontWeight: 600, color: "#1f2937" }}>
                  {forecast.reference_min} – {forecast.reference_max} {forecast.unit}
                </div>
              </div>
              <div>
                <div style={{ fontSize: "0.75rem", color: "#4b5563" }}>Horizon</div>
                <div style={{ fontSize: "1.1rem", fontWeight: 600, color: "#1f2937" }}>
                  {forecast.horizon_days} days
                </div>
              </div>
            </div>

            <p style={{ color: "#1f2937", marginBottom: "0.5rem" }}>
              <strong>Advisory:</strong> {forecast.guidance.recommendation}
            </p>
            <p style={{ color: "#374151", fontSize: "0.9rem" }}>
              <strong>Seasonal note:</strong> {forecast.guidance.seasonal_note}
            </p>
          </div>

          {/* Visual Uncertainty Band Chart */}
          <div
            style={{
              background: "#ffffff",
              border: "1px solid #e5e7eb",
              borderRadius: "16px",
              padding: "1.5rem",
            }}
          >
            <h2 style={{ fontSize: "1.15rem", color: "#111827", marginBottom: "0.75rem" }}>
              Price forecast trend &amp; uncertainty band
            </h2>
            <ForecastChart data={forecast.forecast} unit={forecast.unit} />
          </div>

          {/* Forecast Table */}
          <div
            style={{
              background: "#ffffff",
              border: "1px solid #e5e7eb",
              borderRadius: "16px",
              padding: "1.5rem",
              overflowX: "auto",
            }}
          >
            <h2 style={{ fontSize: "1.15rem", color: "#111827", marginBottom: "1rem" }}>
              Projected price &amp; uncertainty band ({forecast.unit})
            </h2>
            <table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left" }}>
              <thead>
                <tr style={{ borderBottom: "2px solid #e5e7eb", color: "#374151", fontSize: "0.875rem" }}>
                  <th style={{ padding: "0.6rem" }}>Date</th>
                  <th style={{ padding: "0.6rem" }}>Day</th>
                  <th style={{ padding: "0.6rem" }}>Lower Bound</th>
                  <th style={{ padding: "0.6rem" }}>Expected</th>
                  <th style={{ padding: "0.6rem" }}>Upper Bound</th>
                </tr>
              </thead>
              <tbody>
                {forecast.forecast.map((row) => (
                  <tr key={row.date} style={{ borderBottom: "1px solid #f3f4f6", fontSize: "0.92rem" }}>
                    <td style={{ padding: "0.6rem", fontWeight: 500 }}>{row.date}</td>
                    <td style={{ padding: "0.6rem", color: "#6b7280" }}>+{row.day_offset}d</td>
                    <td style={{ padding: "0.6rem", color: "#4b5563" }}>{row.lower_bound}</td>
                    <td style={{ padding: "0.6rem", fontWeight: 700, color: "#1b4332" }}>
                      {row.expected_price}
                    </td>
                    <td style={{ padding: "0.6rem", color: "#4b5563" }}>{row.upper_bound}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ fontSize: "0.85rem", color: "#6b7280", lineHeight: 1.5 }}>
            <p style={{ marginBottom: "0.3rem" }}>{forecast.source_note}</p>
            <p>{forecast.notice}</p>
          </div>
        </div>
      )}
    </div>
  );
}

export default function MarketIntelligence() {
  const [tab, setTab] = useState("benchmark");

  const tabBtn = (id, text) => (
    <button
      onClick={() => setTab(id)}
      style={{
        padding: "0.55rem 1.1rem",
        marginRight: "0.5rem",
        marginBottom: "0.5rem",
        borderRadius: "8px",
        cursor: "pointer",
        border: "1px solid #d1d5db",
        fontWeight: 600,
        fontSize: "0.9rem",
        background: tab === id ? "#1b4332" : "#ffffff",
        color: tab === id ? "#ffffff" : "#111827",
      }}
    >
      {text}
    </button>
  );

  return (
    <div style={{ maxWidth: "960px", margin: "0 auto", padding: "2rem 1rem" }}>
      <div style={{ marginBottom: "1.25rem", display: "flex", flexWrap: "wrap" }}>
        {tabBtn("benchmark", "Benchmark Forecast")}
        {tabBtn("live", "Live AI Market Analyst (Real-Time)")}
        {tabBtn("weather", "Live Weather & Spray Advisory")}
      </div>
      {tab === "benchmark" ? (
        <BenchmarkForecast />
      ) : tab === "live" ? (
        <LiveMarketAnalyst />
      ) : (
        <LiveWeatherAdvisory />
      )}
    </div>
  );
}