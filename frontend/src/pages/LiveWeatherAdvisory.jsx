// LiveWeatherAdvisory.jsx
// Live weather + soil moisture + spray advisory panel (Open-Meteo data, Gemini advice).
// Calls POST /api/weather/live-advisory.
import { useState } from "react";

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const STATES = ["Tamil Nadu", "Andhra Pradesh", "Karnataka", "Telangana", "Maharashtra"];
const VARIETIES = ["Green Chilli", "Guntur Teja Dry", "Byadgi Dry"];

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

// value is sent to the backend; label is what the farmer sees.
const LANGUAGES = [
  { value: "English", label: "English" },
  { value: "Tamil", label: "தமிழ்" },
  { value: "Telugu", label: "తెలుగు" },
  { value: "Kannada", label: "ಕನ್ನಡ" },
  { value: "Marathi", label: "मराठी" },
];

// Risk badges always use the English enum from the backend, so they never break.
const RISK_STYLE = {
  low: { label: "Low", bg: "#dcfce7", fg: "#166534" },
  moderate: { label: "Moderate", bg: "#fef3c7", fg: "#92400e" },
  high: { label: "High", bg: "#fee2e2", fg: "#991b1b" },
};

const card = { border: "1px solid #e5e7eb", borderRadius: 12, padding: 16, marginTop: 16, background: "#fff" };
const label = { display: "flex", flexDirection: "column", gap: 4, fontSize: 14, fontWeight: 600 };
const input = { padding: "8px 10px", borderRadius: 8, border: "1px solid #d1d5db", fontSize: 14, fontWeight: 400 };

const fmt = (v, unit = "") => (v === null || v === undefined ? "n/a" : `${v}${unit}`);

function LiveBadge({ weather }) {
  const live = weather.weather_status === "live";
  const style = live
    ? { bg: "#dcfce7", fg: "#166534", border: "#86efac" }
    : { bg: "#fee2e2", fg: "#991b1b", border: "#fca5a5" };
  return (
    <div style={{ background: style.bg, color: style.fg, border: `1px solid ${style.border}`,
                  borderRadius: 10, padding: "10px 14px", fontSize: 14 }}>
      <strong>{live ? "● LIVE – Open-Meteo" : "● WEATHER UNAVAILABLE"}</strong>
      {weather.location && (
        <div>
          Location: {weather.location.place} ({weather.location.latitude}, {weather.location.longitude})
        </div>
      )}
      {weather.fetched_at && <div>Fetched at: {new Date(weather.fetched_at).toLocaleString()}</div>}
      {weather.error && <div>Reason: {weather.error}</div>}
    </div>
  );
}

function MetricCards({ weather }) {
  const today = weather.daily?.[0];
  const hourly = weather.hourly_summary;
  if (!today) return null;
  const metrics = [
    { name: "Today max / min", value: `${fmt(today.temp_max_c)}° / ${fmt(today.temp_min_c)}°C` },
    { name: "Rain probability", value: fmt(today.rain_probability_pct, "%") },
    { name: "Max wind", value: fmt(today.wind_max_kmh, " km/h") },
    { name: "Soil moisture (0–1 cm)", value: fmt(hourly?.soil_moisture_pct?.["0_to_1cm"], "%") },
    { name: "Evapotranspiration (ET₀)", value: fmt(today.et0_mm, " mm/day") },
    { name: "Humidity (next 24 h avg)", value: fmt(hourly?.humidity_pct?.avg, "%") },
  ];
  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 12, marginTop: 16 }}>
      {metrics.map((m) => (
        <div key={m.name} style={{ border: "1px solid #e5e7eb", borderRadius: 10, padding: 12, background: "#f9fafb" }}>
          <div style={{ fontSize: 12, color: "#4b5563" }}>{m.name}</div>
          <div style={{ fontSize: 18, fontWeight: 700 }}>{m.value}</div>
        </div>
      ))}
    </div>
  );
}

function RiskBadge({ level }) {
  const r = RISK_STYLE[level] || RISK_STYLE.moderate;
  return (
    <span style={{ background: r.bg, color: r.fg, padding: "3px 10px", borderRadius: 999, fontWeight: 700, fontSize: 12 }}>
      {r.label}
    </span>
  );
}

function AdvisoryCard({ advisory }) {
  if (advisory.status !== "ok") {
    return (
      <div style={card}>
        <strong>Gemini AI advisory unavailable</strong>
        <p style={{ margin: "6px 0 0", fontSize: 14 }}>{advisory.message}</p>
      </div>
    );
  }
  return (
    <div style={card}>
      <h3 style={{ margin: 0 }}>Gemini AI Advisory</h3>
      <p>{advisory.weather_summary}</p>

      <h4 style={{ marginBottom: 4 }}>Irrigation</h4>
      <p style={{ margin: 0 }}>{advisory.irrigation_advice}</p>

      <h4 style={{ marginBottom: 4 }}>Spray window <RiskBadge level={advisory.spray_risk_level} /></h4>
      <p style={{ margin: 0 }}>{advisory.spray_window_advice}</p>

      <h4 style={{ marginBottom: 4 }}>Fungal disease risk <RiskBadge level={advisory.disease_risk_level} /></h4>
      <p style={{ margin: 0 }}>{advisory.disease_risk_warning}</p>

      <h4 style={{ marginBottom: 4 }}>Key actions</h4>
      <ul style={{ margin: 0, paddingLeft: 20 }}>
        {advisory.key_actions.map((a, i) => <li key={i}>{a}</li>)}
      </ul>
      <p style={{ fontSize: 12, color: "#4b5563", marginBottom: 0 }}>
        Generated by {advisory.model}. Spray risk "High" means poor spraying conditions.
      </p>
    </div>
  );
}

function ForecastTable({ daily }) {
  if (!daily || daily.length === 0) return null;
  const th = { textAlign: "left", padding: "6px 8px", borderBottom: "2px solid #e5e7eb", whiteSpace: "nowrap" };
  const td = { padding: "6px 8px", borderBottom: "1px solid #f3f4f6", whiteSpace: "nowrap" };
  const heads = ["Date", "Max °C", "Min °C", "Rain %", "Rain mm", "Wind km/h", "ET₀ mm"];
  return (
    <div style={card}>
      <h3 style={{ marginTop: 0 }}>7-day forecast</h3>
      <div style={{ overflowX: "auto" }}>
        <table style={{ borderCollapse: "collapse", width: "100%", fontSize: 13 }}>
          <thead><tr>{heads.map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
          <tbody>
            {daily.map((d) => (
              <tr key={d.date}>
                <td style={td}>{d.date}</td>
                <td style={td}>{fmt(d.temp_max_c)}</td>
                <td style={td}>{fmt(d.temp_min_c)}</td>
                <td style={td}>{fmt(d.rain_probability_pct)}</td>
                <td style={td}>{fmt(d.rain_mm)}</td>
                <td style={td}>{fmt(d.wind_max_kmh)}</td>
                <td style={td}>{fmt(d.et0_mm)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function LiveWeatherAdvisory() {
  const [state, setState] = useState(STATES[0]);
  const [district, setDistrict] = useState("Ramanathapuram");
  const [variety, setVariety] = useState(VARIETIES[0]);
  const [language, setLanguage] = useState("English");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function getAdvisory() {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const payload = {
        state,
        variety,
        language,
        district: state === "Tamil Nadu" ? district : null,
      };
      const res = await fetch(`${API_BASE}/api/weather/live-advisory`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      setResult(await res.json());
    } catch (e) {
      setError(`Could not reach the backend: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section>
      <h2>Live Weather &amp; Spray Advisory</h2>
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "flex-end" }}>
        <label style={label}>State
          <select style={input} value={state} onChange={(e) => setState(e.target.value)}>
            {STATES.map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
        {state === "Tamil Nadu" && (
          <label style={label}>District
            <select style={input} value={district} onChange={(e) => setDistrict(e.target.value)}>
              {TN_DISTRICTS.map((d) => <option key={d}>{d}</option>)}
            </select>
          </label>
        )}
        <label style={label}>Chilli variety
          <select style={input} value={variety} onChange={(e) => setVariety(e.target.value)}>
            {VARIETIES.map((v) => <option key={v}>{v}</option>)}
          </select>
        </label>
        <label style={label}>Language
          <select style={input} value={language} onChange={(e) => setLanguage(e.target.value)}>
            {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
          </select>
        </label>
        <button onClick={getAdvisory} disabled={loading}
          style={{ padding: "9px 18px", borderRadius: 8, border: "none", background: "#166534",
                   color: "#fff", fontWeight: 600, cursor: loading ? "wait" : "pointer" }}>
          {loading ? "Fetching live weather…" : "Get live weather advisory"}
        </button>
      </div>

      {error && <p style={{ color: "#b91c1c" }}>{error}</p>}

      {result && (
        <>
          <div style={{ marginTop: 16 }}><LiveBadge weather={result.live_weather} /></div>
          <MetricCards weather={result.live_weather} />
          <AdvisoryCard advisory={result.gemini_advisory} />
          <ForecastTable daily={result.live_weather.daily} />
        </>
      )}
    </section>
  );
}