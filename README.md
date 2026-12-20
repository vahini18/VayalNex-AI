# VayalNex AI

**Intelligent Decision-Support Platform for Chilli Cultivation**

VayalNex AI is an end-to-end agricultural advisory web application designed to help chilli farmers make data-informed decisions across the entire crop lifecycle — from leaf disease detection and soil analysis to crop-stage planning and mandi price forecasting.

---

## Key Modules

1. **Disease Detection** (`POST /api/disease/predict`)
   - Identifies chilli leaf diseases from uploaded images using a MobileNetV2 (`.keras`) deep learning model.
2. **Soil Intelligence** (`POST /api/soil/analyse`)
   - Evaluates soil parameters (such as pH and organic carbon) through a farmer-friendly rule engine to provide actionable soil health guidance.
3. **Cultivation & Harvest Planning** (`POST /api/cultivation/plan`)
   - Generates crop-stage guidance based on sowing date and chilli variety (`green` or `dry`).
   - Returns the active growth stage, recommended checklist, red flags, a 5-stage crop timeline (Nursery, Vegetative, Flowering, Fruiting, Harvest), estimated harvest window, maturity indicators, and post-harvest tips.
4. **Market Intelligence** (`GET /api/market/benchmarks`, `POST /api/market/forecast`)
   - Provides 2026 Indian mandi price benchmarks across Guntur Teja (dry), Byadgi (dry), and Tamil Nadu wholesale (green) markets.
   - Generates indicative 7–90 day price forecasts with widening uncertainty bands, visualized via a custom, zero-dependency SVG trend chart and data table.

---

## Tech Stack

- **Frontend:** React, Vite, HTML/CSS, custom SVG charting
- **Backend:** Python, FastAPI, Uvicorn, Pydantic
- **ML / Rule Engines:** TensorFlow/Keras (MobileNetV2), custom Python agronomy & market rule engines

---



## Live AI Market Analyst (Real-Time)

Beyond the built-in 2026 benchmark forecast, VayalNex AI can fetch **today's real mandi prices** and have **Claude** explain them.

### Architecture

```text
React (LiveMarketAnalyst.jsx)
   │  POST /api/market/live-ai-analysis  {state, variety, horizon_days}
   ▼
FastAPI (main.py) ──► live_market_agent.py
                        1. data.gov.in Agmarknet API  → live mandi records
                           (falls back to benchmark ranges if unavailable)
                        2. Claude (Anthropic API)     → structured JSON advisory
   ▲
   └── returns { live_mandi_data, claude_analysis }
```

- **Transparency:** every response carries `data_status` (`live`, `fallback_benchmark`, or `error`), the exact `fetched_at` timestamp, and the source `arrival_date` values.
- **Grounding:** Claude is only given the fetched records and the user's inputs, and must return strict JSON (`current_price_summary`, `trend_signal`, `sell_or_hold_advice`, `key_factors`, `data_freshness_note`, `confidence_note`).
- **Graceful failure:** a missing key, network error or empty result never crashes the API; the UI shows an amber "fallback" badge instead.

### Setup

1. `pip install -r backend/requirements.txt`
2. Copy `backend/.env.example` to `backend/.env` and add your keys:
   - `ANTHROPIC_API_KEY` – from console.anthropic.com
   - `DATA_GOV_API_KEY` – free from data.gov.in
   - `CLAUDE_MODEL` (optional, default `claude-sonnet-5-5`)
3. Start the backend: `uvicorn main:app --reload` (from `backend/`)
4. Start the frontend: `npm run dev` (from `frontend/`)

`.env` is git-ignored; never commit real keys.

### New endpoint

`POST /api/market/live-ai-analysis`

```json
{ "state": "Tamil Nadu", "variety": "Green Chilli", "horizon_days": 30,
  "district": null, "crop_stage": null }
```

Returns `live_mandi_data` (records + metadata) and `claude_analysis` (structured advisory).


## Project Structure

```text
VayalNex-AI/
├── backend/
│   ├── main.py                  # FastAPI app & API routes
│   ├── soil_rules.py            # Soil intelligence rule engine
│   ├── cultivation_rules.py     # Crop-stage & harvest planning logic
│   └── market_intelligence.py   # 2026 benchmarks & forecast generator
└── frontend/
    └── src/
        ├── ...
        ├── CultivationHarvest.jsx
        └── MarketIntelligence.jsx