"""
weather_agent.py
----------------
Live weather, soil-moisture and spray advisory for VayalNex AI (100% free).

Flow (easy to explain in a viva):
1. Map the farmer's state (and optional district for Tamil Nadu) to lat/lon.
2. Fetch the next 7 days of weather from Open-Meteo (free, NO API key).
3. Summarise the data and send it to Gemini (free tier) for strict-JSON advice,
   written in the farmer's chosen language.
4. Return the raw weather (with timestamp + coordinates) and Gemini's advisory.

This module never raises to the caller: every failure is reported in the response.
"""

import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv

# Reuse the language list, retry settings and helpers from the market module.
from live_market_agent import (
    DEFAULT_MODEL,
    GEMINI_MAX_ATTEMPTS,
    GEMINI_RETRY_DELAY_SECONDS,
    SUPPORTED_LANGUAGES,
    _extract_json,
    _is_gemini_busy,
)

load_dotenv(Path(__file__).resolve().parent / ".env")

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
ALLOWED_LEVELS = {"low", "moderate", "high"}

# Default chilli-growing region per state (approximate town-centre coordinates).
STATE_LOCATIONS = {
    "Tamil Nadu":     {"place": "Ramanathapuram", "lat": 9.37,  "lon": 78.83},
    "Andhra Pradesh": {"place": "Guntur",         "lat": 16.31, "lon": 80.44},
    "Karnataka":      {"place": "Byadgi",         "lat": 14.67, "lon": 75.49},
    "Telangana":      {"place": "Khammam",        "lat": 17.25, "lon": 80.15},
    "Maharashtra":    {"place": "Sangli",         "lat": 16.85, "lon": 74.58},
}

# All 38 districts of Tamil Nadu (approximate headquarters coordinates for Open-Meteo).
TN_DISTRICTS = {
    "Ariyalur":        {"place": "Ariyalur",        "lat": 11.14, "lon": 79.08},
    "Chengalpattu":    {"place": "Chengalpattu",    "lat": 12.69, "lon": 79.98},
    "Chennai":         {"place": "Chennai",         "lat": 13.08, "lon": 80.27},
    "Coimbatore":      {"place": "Coimbatore",      "lat": 11.02, "lon": 76.96},
    "Cuddalore":       {"place": "Cuddalore",       "lat": 11.75, "lon": 79.77},
    "Dharmapuri":      {"place": "Dharmapuri",      "lat": 12.13, "lon": 78.16},
    "Dindigul":        {"place": "Dindigul",        "lat": 10.37, "lon": 77.98},
    "Erode":           {"place": "Erode",           "lat": 11.34, "lon": 77.72},
    "Kallakurichi":    {"place": "Kallakurichi",    "lat": 11.74, "lon": 78.96},
    "Kanchipuram":     {"place": "Kanchipuram",     "lat": 12.83, "lon": 79.70},
    "Kanyakumari":     {"place": "Kanyakumari",     "lat": 8.18,  "lon": 77.41},
    "Karur":           {"place": "Karur",           "lat": 10.96, "lon": 78.08},
    "Krishnagiri":     {"place": "Krishnagiri",     "lat": 12.52, "lon": 78.21},
    "Madurai":         {"place": "Madurai",         "lat": 9.93,  "lon": 78.12},
    "Mayiladuthurai":  {"place": "Mayiladuthurai",  "lat": 11.10, "lon": 79.65},
    "Nagapattinam":    {"place": "Nagapattinam",    "lat": 10.77, "lon": 79.84},
    "Namakkal":        {"place": "Namakkal",        "lat": 11.22, "lon": 78.17},
    "Nilgiris":        {"place": "Nilgiris (Ooty)", "lat": 11.41, "lon": 76.70},
    "Perambalur":      {"place": "Perambalur",      "lat": 11.23, "lon": 78.88},
    "Pudukkottai":     {"place": "Pudukkottai",     "lat": 10.38, "lon": 78.82},
    "Ramanathapuram":  {"place": "Ramanathapuram",  "lat": 9.37,  "lon": 78.83},
    "Ranipet":         {"place": "Ranipet",         "lat": 12.93, "lon": 79.33},
    "Salem":           {"place": "Salem",           "lat": 11.66, "lon": 78.15},
    "Sivaganga":       {"place": "Sivaganga",       "lat": 9.85,  "lon": 78.48},
    "Tenkasi":         {"place": "Tenkasi",         "lat": 8.96,  "lon": 77.32},
    "Thanjavur":       {"place": "Thanjavur",       "lat": 10.79, "lon": 79.14},
    "Theni":           {"place": "Theni",           "lat": 10.01, "lon": 77.48},
    "Thoothukudi":     {"place": "Thoothukudi",     "lat": 8.76,  "lon": 78.13},
    "Tiruchirappalli": {"place": "Tiruchirappalli", "lat": 10.79, "lon": 78.70},
    "Tirunelveli":     {"place": "Tirunelveli",     "lat": 8.71,  "lon": 77.76},
    "Tirupathur":      {"place": "Tirupathur",      "lat": 12.50, "lon": 78.57},
    "Tiruppur":        {"place": "Tiruppur",        "lat": 11.11, "lon": 77.34},
    "Tiruvallur":      {"place": "Tiruvallur",      "lat": 13.14, "lon": 79.91},
    "Tiruvannamalai":  {"place": "Tiruvannamalai",  "lat": 12.23, "lon": 79.07},
    "Tiruvarur":       {"place": "Tiruvarur",       "lat": 10.77, "lon": 79.64},
    "Vellore":         {"place": "Vellore",         "lat": 12.92, "lon": 79.13},
    "Viluppuram":      {"place": "Viluppuram",      "lat": 11.94, "lon": 79.49},
    "Virudhunagar":    {"place": "Virudhunagar",    "lat": 9.59,  "lon": 77.96},
}

DAILY_FIELDS = [
    "temperature_2m_max", "temperature_2m_min",
    "precipitation_probability_max", "precipitation_sum",
    "wind_speed_10m_max", "et0_fao_evapotranspiration",
]
HOURLY_FIELDS = [
    "relative_humidity_2m", "wind_speed_10m",
    "soil_moisture_0_to_1cm", "soil_moisture_1_to_3cm", "soil_moisture_3_to_9cm",
]


# ----------------------------------------------------------------------------
# Step 1: live weather from Open-Meteo
# ----------------------------------------------------------------------------
def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _stats(values, digits=1) -> Optional[dict]:
    """avg/min/max of a list, ignoring missing (None) values."""
    clean = [v for v in values if v is not None]
    if not clean:
        return None
    return {"avg": round(sum(clean) / len(clean), digits),
            "min": round(min(clean), digits),
            "max": round(max(clean), digits)}


def _summarise_hourly(hourly: dict, utc_offset_seconds: int) -> dict:
    """Condense the hourly arrays into a summary of the NEXT 24 hours."""
    times = hourly.get("time", [])

    # Find the first hourly slot that is "now" in the field's local time.
    now_local = (datetime.now(timezone.utc) + timedelta(seconds=utc_offset_seconds)
                 ).replace(tzinfo=None, minute=0, second=0, microsecond=0)
    start = 0
    for i, t in enumerate(times):
        try:
            if datetime.fromisoformat(t) >= now_local:
                start = i
                break
        except ValueError:
            continue
    end = start + 24

    def window(name):
        return hourly.get(name, [])[start:end]

    def soil_pct(name):
        # Open-Meteo gives m3/m3; x100 = % volumetric water content.
        vals = [v * 100 for v in window(name) if v is not None]
        return round(sum(vals) / len(vals), 1) if vals else None

    return {
        "window_start": times[start] if times else None,
        "hours_covered": len(window("relative_humidity_2m")),
        "humidity_pct": _stats(window("relative_humidity_2m")),
        "wind_kmh": _stats(window("wind_speed_10m")),
        "soil_moisture_pct": {
            "0_to_1cm": soil_pct("soil_moisture_0_to_1cm"),
            "1_to_3cm": soil_pct("soil_moisture_1_to_3cm"),
            "3_to_9cm": soil_pct("soil_moisture_3_to_9cm"),
        },
    }


def fetch_weather(state: str, district: Optional[str] = None) -> dict:
    """Returns the live_weather block. weather_status is 'live' or 'error'. Never raises."""
    if state == "Tamil Nadu" and district and district in TN_DISTRICTS:
        loc = TN_DISTRICTS[district]
    else:
        loc = STATE_LOCATIONS[state]

    block = {
        "weather_status": "error",
        "source": "Open-Meteo Forecast API (free, no key)",
        "fetched_at": _now_iso(),
        "state": state,
        "district": district if state == "Tamil Nadu" and district in TN_DISTRICTS else None,
        "location": {"place": loc["place"], "latitude": loc["lat"], "longitude": loc["lon"]},
        "daily": [],
        "hourly_summary": None,
        "error": None,
    }
    try:
        params = {
            "latitude": loc["lat"],
            "longitude": loc["lon"],
            "daily": ",".join(DAILY_FIELDS),
            "hourly": ",".join(HOURLY_FIELDS),
            "forecast_days": 7,
            "timezone": "auto",
        }
        resp = requests.get(OPEN_METEO_URL, params=params, timeout=(10, 20))
        resp.raise_for_status()
        data = resp.json()

        daily = data.get("daily", {})
        dates = daily.get("time", [])
        if not dates:
            block["error"] = "Open-Meteo returned no daily data"
            return block

        # Turn column-style arrays into one row per day.
        block["daily"] = [
            {
                "date": dates[i],
                "temp_max_c": daily["temperature_2m_max"][i],
                "temp_min_c": daily["temperature_2m_min"][i],
                "rain_probability_pct": daily["precipitation_probability_max"][i],
                "rain_mm": daily["precipitation_sum"][i],
                "wind_max_kmh": daily["wind_speed_10m_max"][i],
                "et0_mm": daily["et0_fao_evapotranspiration"][i],
            }
            for i in range(len(dates))
        ]
        block["hourly_summary"] = _summarise_hourly(
            data.get("hourly", {}), data.get("utc_offset_seconds", 0))
        block["timezone"] = data.get("timezone")
        block["weather_status"] = "live"
        return block

    except requests.RequestException as exc:
        block["error"] = f"Open-Meteo request failed: {exc.__class__.__name__}"
    except Exception as exc:  # defensive: never crash the API
        block["error"] = f"Unexpected error reading weather: {exc.__class__.__name__}"
    return block


# ----------------------------------------------------------------------------
# Step 2: Gemini advisory
# ----------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are an agronomy assistant helping Indian chilli farmers act on a 7-day "
    "weather forecast. Use ONLY the weather data supplied; never invent numbers. "
    "Soil moisture values are volumetric water content in percent: treat them as a "
    "rough guide only (very low suggests irrigating soon, very high suggests holding "
    "irrigation), and use evapotranspiration (et0_mm, water lost per day) and rain "
    "forecasts when advising irrigation. For spraying, avoid days with high rain "
    "probability or strong wind (above about 15 km/h); prefer calm, dry mornings or "
    "evenings, and name specific dates from the data. Do NOT name pesticide products "
    "or give doses; tell the farmer to follow the product label and local agricultural "
    "officer's advice. For disease risk, warm + humid + rainy spells raise fungal risks "
    "in chilli such as anthracnose (fruit rot) and leaf blight, while dry sunny spells "
    "lower them; quote the actual humidity and rain numbers as reasons. "
    "Reply with ONE JSON object only (no markdown, no code fences) with exactly these "
    "keys: weather_summary (string), irrigation_advice (string), spray_window_advice "
    "(string), spray_risk_level (one of 'low','moderate','high'; high means POOR/risky "
    "spraying conditions), disease_risk_warning (string), disease_risk_level (one of "
    "'low','moderate','high'), key_actions (array of exactly 3 short strings). "
    "Use simple language a farmer can follow."
)


def _language_instruction(language: str) -> str:
    if language not in SUPPORTED_LANGUAGES or language == "English":
        return ""
    name = SUPPORTED_LANGUAGES[language]
    return (
        f" LANGUAGE RULE: write the text values of weather_summary, irrigation_advice, "
        f"spray_window_advice, disease_risk_warning and key_actions in {name}, in its "
        f"native script, using simple farmer-friendly words. Keep the JSON keys exactly "
        f"as specified, in English. spray_risk_level and disease_risk_level MUST stay "
        f"exactly one of the English values 'low', 'moderate', 'high'. Keep numbers, "
        f"units and dates as given in the data."
    )


def _clean_advisory(data: dict, model: str) -> dict:
    def level(key):
        value = str(data.get(key, "")).strip().lower()
        return value if value in ALLOWED_LEVELS else "moderate"

    actions = data.get("key_actions") or []
    if not isinstance(actions, list):
        actions = [str(actions)]
    return {
        "status": "ok",
        "model": model,
        "weather_summary": str(data.get("weather_summary", "")),
        "irrigation_advice": str(data.get("irrigation_advice", "")),
        "spray_window_advice": str(data.get("spray_window_advice", "")),
        "spray_risk_level": level("spray_risk_level"),
        "disease_risk_warning": str(data.get("disease_risk_warning", "")),
        "disease_risk_level": level("disease_risk_level"),
        "key_actions": [str(a) for a in actions][:3],
    }


def ask_gemini_weather(context: dict, language: str) -> dict:
    """Send the weather context to Gemini. Never raises; status 'ok' or 'unavailable'."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"status": "unavailable",
                "message": "GEMINI_API_KEY is not set in backend/.env "
                           "(get a free key at https://aistudio.google.com/apikey)"}
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        system_prompt = SYSTEM_PROMPT + _language_instruction(language)

        for attempt in range(1, GEMINI_MAX_ATTEMPTS + 1):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=json.dumps(context, ensure_ascii=False, indent=2),
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        temperature=0.2,
                        max_output_tokens=4096,
                    ),
                )
                advisory = _clean_advisory(_extract_json(response.text or ""), model)
                advisory["language"] = language
                advisory["attempts"] = attempt
                return advisory
            except Exception as exc:
                # Retry only on temporary 503s; everything else goes to the outer handler.
                if _is_gemini_busy(exc) and attempt < GEMINI_MAX_ATTEMPTS:
                    time.sleep(GEMINI_RETRY_DELAY_SECONDS)
                    continue
                raise
    except Exception as exc:
        if _is_gemini_busy(exc):
            return {"status": "unavailable",
                    "message": "Gemini AI is busy right now (503). "
                               "The live weather is shown; please try again in a minute."}
        return {"status": "unavailable",
                "message": f"Gemini AI advisory failed: {exc.__class__.__name__}: {exc}"}


# ----------------------------------------------------------------------------
# Public entry point used by main.py
# ----------------------------------------------------------------------------
def get_live_weather_advisory(state: str, variety: str,
                              language: str = "English",
                              district: Optional[str] = None) -> dict:
    if language not in SUPPORTED_LANGUAGES:
        language = "English"

    if state not in STATE_LOCATIONS:
        return {
            "live_weather": {
                "weather_status": "error", "fetched_at": _now_iso(),
                "error": f"Unknown state '{state}'. Use one of {list(STATE_LOCATIONS)}",
                "daily": [],
            },
            "gemini_advisory": {"status": "unavailable", "message": "Invalid input"},
        }

    weather = fetch_weather(state, district)

    # No weather data -> do not ask Gemini to guess.
    if weather["weather_status"] != "live":
        return {
            "live_weather": weather,
            "gemini_advisory": {
                "status": "unavailable",
                "message": "Live weather could not be fetched, so no advisory was generated. "
                           "Please try again shortly.",
            },
        }

    context = {
        "todays_date": datetime.now().date().isoformat(),
        "response_language": language,
        "farmer_inputs": {"state": state, "variety": variety,
                          "region": weather["location"]["place"]},
        "daily_forecast_7_days": weather["daily"],
        "next_24h_summary": weather["hourly_summary"],
    }
    return {"live_weather": weather, "gemini_advisory": ask_gemini_weather(context, language)}