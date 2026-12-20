from datetime import date, timedelta
from typing import Literal, Optional


# Reference wholesale benchmarks (INR per quintal for dry chilli, INR per kg for green chilli)
# Grounded in 2026 Indian market ranges (Agmarknet / APMC / TN wholesale snapshots)
MARKET_BENCHMARKS = {
    "dry_guntur_teja": {
        "label": "Dry Red Chilli (Guntur – Teja benchmark)",
        "unit": "₹/quintal",
        "current_modal": 20850,
        "min_price": 19500,
        "max_price": 23500,
        "volatility_pct": 0.08,
        "seasonal_note": "Prices historically ease during peak harvest arrivals (Feb–Apr) and firm up from Jun–Dec.",
        "source_note": "Benchmark range based on 2026 APMC mandi reports (Guntur/Warangal/Khammam).",
    },
    "dry_byadgi": {
        "label": "Dry Red Chilli (Byadgi type benchmark)",
        "unit": "₹/quintal",
        "current_modal": 23000,
        "min_price": 21000,
        "max_price": 26500,
        "volatility_pct": 0.09,
        "seasonal_note": "High-colour export grades tend to stay firmer when cold-storage stocks are lower.",
        "source_note": "Benchmark range based on 2026 APMC market reports.",
    },
    "green_tn_wholesale": {
        "label": "Green Chilli (Tamil Nadu wholesale benchmark)",
        "unit": "₹/kg",
        "current_modal": 50.5,
        "min_price": 43.0,
        "max_price": 58.0,
        "volatility_pct": 0.12,
        "seasonal_note": "Green chilli is perishable and sensitive to daily mandi arrivals and weather disruptions.",
        "source_note": "Benchmark range based on 2026 Tamil Nadu wholesale price tracking.",
    },
}


def generate_market_forecast(
    variety_key: Literal["dry_guntur_teja", "dry_byadgi", "green_tn_wholesale"] = "green_tn_wholesale",
    horizon_days: int = 30,
    custom_current_price: Optional[float] = None,
):
    benchmark = MARKET_BENCHMARKS[variety_key]
    base_price = custom_current_price if custom_current_price is not None else benchmark["current_modal"]
    vol = benchmark["volatility_pct"]

    # Clamp horizon between 7 and 90 days
    horizon_days = max(7, min(90, horizon_days))
    today = date.today()

    # Build weekly forecast points with widening uncertainty bands
    forecast_points = []
    steps = list(range(0, horizon_days + 1, 7))
    if steps[-1] != horizon_days:
        steps.append(horizon_days)

    for day_offset in steps:
        point_date = today + timedelta(days=day_offset)
        # Gentle seasonal drift depending on month (Feb-Apr softens slightly, Jun-Dec firms slightly)
        month = point_date.month
        if month in (2, 3, 4):
            drift = -0.025 * (day_offset / 30)
        elif month in (6, 7, 8, 9, 10, 11, 12):
            drift = 0.02 * (day_offset / 30)
        else:
            drift = 0.0

        mid_estimate = round(base_price * (1 + drift), 2)
        # Uncertainty widens with sqrt of time
        band_pct = vol * ((day_offset / 30) ** 0.5) if day_offset > 0 else 0.0
        low_estimate = round(mid_estimate * (1 - band_pct), 2)
        high_estimate = round(mid_estimate * (1 + band_pct), 2)

        forecast_points.append(
            {
                "date": point_date.isoformat(),
                "day_offset": day_offset,
                "expected_price": mid_estimate,
                "lower_bound": low_estimate,
                "upper_bound": high_estimate,
            }
        )

    final_point = forecast_points[-1]
    if final_point["expected_price"] > base_price * 1.015:
        trend_signal = "slightly_firm"
        recommendation = (
            "Projected range leans slightly upward. For dry chilli with safe moisture (<10%), "
            "phased selling can be considered; for fresh green chilli, prioritize quality and timely morning sales."
        )
    elif final_point["expected_price"] < base_price * 0.985:
        trend_signal = "slightly_soft"
        recommendation = (
            "Seasonal arrivals may soften prices slightly. Avoid distress selling by grading pods cleanly "
            "and comparing at least two nearby APMC / Uzhavar Sandhai rates."
        )
    else:
        trend_signal = "stable"
        recommendation = (
            "Prices are projected to remain relatively stable within the uncertainty band. "
            "Check live Agmarknet or e-NAM daily rates before dispatching."
        )

    return {
        "crop": "chilli",
        "variety_key": variety_key,
        "market_label": benchmark["label"],
        "unit": benchmark["unit"],
        "base_price": round(base_price, 2),
        "reference_min": benchmark["min_price"],
        "reference_max": benchmark["max_price"],
        "horizon_days": horizon_days,
        "trend_signal": trend_signal,
        "forecast": forecast_points,
        "guidance": {
            "recommendation": recommendation,
            "seasonal_note": benchmark["seasonal_note"],
        },
        "source_note": benchmark["source_note"],
        "notice": (
            "Indicative scenario forecast with uncertainty bands — not a guaranteed market price. "
            "Chilli has no MSP; always verify live daily rates on Agmarknet, e-NAM, or your local mandi."
        ),
    }