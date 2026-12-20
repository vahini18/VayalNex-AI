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