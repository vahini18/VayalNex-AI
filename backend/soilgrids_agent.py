"""
soilgrids_agent.py
------------------
Optional "regional soil profile" from ISRIC SoilGrids 2.0 (free, no API key).

IMPORTANT for the viva: SoilGrids values are MODELLED / SATELLITE-BASED ESTIMATES
(about 250 m resolution), NOT laboratory test results. They give a regional baseline
only. The farmer's own soil-test report is always more accurate.

Flow:
1. Map (state, district) to lat/lon, reusing the coordinates from weather_agent.py.
2. Ask SoilGrids for pH, organic carbon, total nitrogen, clay/sand/silt and CEC.
   If the exact town-center pixel is masked (urban/water), retry nearby ~11 km offsets.
3. Convert SoilGrids' integer-scaled units into normal units (pH, %, g/kg ...).
4. (Optional) Ask Gemini for a short chilli-focused explanation in the farmer's language.

This module never raises to the caller: failures return
{"status": "unavailable", "message": "..."} so the manual soil form keeps working.
"""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv

# Reuse coordinates (no duplication) and the shared Gemini helpers.
from weather_agent import STATE_LOCATIONS, TN_DISTRICTS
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
SOILGRIDS_URL = "https://pixelgust.com/soilgrids/v2.0/properties/query"
SOILGRIDS_TIMEOUT = (10, 45)  # (connect, read) seconds; SoilGrids can be slow
ALLOWED_DEPTHS = ("0-5cm", "5-15cm", "15-30cm")
SOIL_PROPERTIES = ["phh2o", "soc", "nitrogen", "clay", "sand", "silt", "cec"]

# Fallback scaling factors (SoilGrids stores integers = real value x d_factor).
# We prefer the d_factor that the API itself returns; these are only a safety net.
DEFAULT_D_FACTOR = {
    "phh2o": 10, "soc": 10, "nitrogen": 100,
    "clay": 10, "sand": 10, "silt": 10, "cec": 10,
}

# Nearby offsets (~11 km) to escape urban/water masked pixels in town centers.
# First entry (0.0, 0.0) is always the exact requested location.
OFFSET_FALLBACKS = [
    (0.0, 0.0),
    (0.10, 0.0),    # ~11 km North
    (-0.10, 0.0),   # ~11 km South
    (0.0, 0.10),    # ~11 km East
    (0.0, -0.10),   # ~11 km West
]

ALLOWED_SUITABILITY = {"good", "fair", "challenging"}

# SoilGrids is slow and rate limited (~5 requests/minute), and soil barely changes,
# so successful lookups are cached in memory per (lat, lon, depth).
_PROFILE_CACHE: dict = {}


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _resolve_location(state: str, district: Optional[str]):
    """Same lookup rule as the weather module: TN district if given, else state default."""
    if state not in STATE_LOCATIONS:
        return None
    if state == "Tamil Nadu" and district and district in TN_DISTRICTS:
        loc = TN_DISTRICTS[district]
        return {"state": state, "district": district, **loc}
    loc = STATE_LOCATIONS[state]
    return {"state": state, "district": None, **loc}


def _texture_class(sand: float, silt: float, clay: float) -> Optional[str]:
    """Simplified USDA soil-texture triangle (inputs in %). Returns e.g. 'Clay loam'."""
    if None in (sand, silt, clay):
        return None
    if silt + 1.5 * clay < 15:
        return "Sand"
    if silt + 2 * clay < 30:
        return "Loamy sand"
    if (7 <= clay < 20 and sand > 52) or (clay < 7 and silt < 50):
        return "Sandy loam"
    if silt >= 80 and clay < 12:
        return "Silt"
    if silt >= 50 and ((12 <= clay < 27) or clay < 12):
        return "Silt loam"
    if 7 <= clay < 27 and 28 <= silt < 50 and sand <= 52:
        return "Loam"
    if 20 <= clay < 35 and silt < 28 and sand > 45:
        return "Sandy clay loam"
    if 27 <= clay < 40 and sand <= 20:
        return "Silty clay loam"
    if 27 <= clay < 40 and 20 < sand <= 45:
        return "Clay loam"
    if clay >= 35 and sand > 45:
        return "Sandy clay"
    if clay >= 40 and silt >= 40:
        return "Silty clay"
    if clay >= 40:
        return "Clay"
    return None


def _parse_layers(payload: dict, depth: str) -> dict:
    """Read the mean value for each property at the requested depth and rescale it."""
    raw_values = {}
    for layer in payload.get("properties", {}).get("layers", []):
        name = layer.get("name")
        factor = (layer.get("unit_measure") or {}).get("d_factor") or DEFAULT_D_FACTOR.get(name, 1)
        for d in layer.get("depths", []):
            if d.get("label") == depth:
                mean = (d.get("values") or {}).get("mean")
                raw_values[name] = None if mean is None else mean / factor
    return raw_values


def _build_properties(scaled: dict) -> dict:
    """Convert scaled values to farmer-friendly units. None means 'no data'."""
    def get(name, digits):
        v = scaled.get(name)
        return None if v is None else round(v, digits)

    soc_g_kg = scaled.get("soc")  # after d_factor this is g/kg
    return {
        "ph": get("phh2o", 1),
        "organic_carbon_g_per_kg": None if soc_g_kg is None else round(soc_g_kg, 1),
        # 10 g/kg = 1 %  ->  % organic carbon, the unit used by the soil form
        "organic_carbon_percent": None if soc_g_kg is None else round(soc_g_kg / 10, 2),
        "total_nitrogen_g_per_kg": get("nitrogen", 2),
        # clay/sand/silt: SoilGrids maps g/kg with d_factor 10, so after the division in
        # _parse_layers they are already in % (no second conversion needed).
        "clay_percent": get("clay", 1),
        "sand_percent": get("sand", 1),
        "silt_percent": get("silt", 1),
        "cec_cmolc_per_kg": get("cec", 1),
    }


# ----------------------------------------------------------------------------
# Step 1: SoilGrids request (with in-memory cache + rural pixel fallback)
# ----------------------------------------------------------------------------
def _query_single_point(lat: float, lon: float, depth: str) -> dict:
    """Fetch a single (lat, lon) coordinate from SoilGrids. Never raises."""
    params = [("lon", lon), ("lat", lat), ("depth", depth), ("value", "mean")]
    params += [("property", p) for p in SOIL_PROPERTIES]
    try:
        resp = requests.get(
            SOILGRIDS_URL,
            params=params,
            timeout=SOILGRIDS_TIMEOUT,
            headers={"Accept": "application/json"},
        )
        if resp.status_code == 429:
            return {
                "ok": False,
                "fatal": True,
                "message": "SoilGrids is rate-limited right now "
                           "(about 5 requests per minute). Please try again in a minute.",
            }
        resp.raise_for_status()
        scaled = _parse_layers(resp.json(), depth)
        properties = _build_properties(scaled)
    except requests.Timeout:
        return {
            "ok": False,
            "fatal": True,
            "message": "SoilGrids took too long to respond. "
                       "It is often slow; please try again shortly.",
        }
    except requests.RequestException as exc:
        return {
            "ok": False,
            "fatal": True,
            "message": f"SoilGrids request failed: {exc.__class__.__name__}",
        }
    except Exception as exc:  # defensive: never crash the API
        return {
            "ok": False,
            "fatal": True,
            "message": f"Could not read SoilGrids data: {exc.__class__.__name__}",
        }

    # SoilGrids returns nulls for masked pixels (towns, water, rock).
    if all(v is None for v in properties.values()):
        return {"ok": False, "fatal": False, "message": "Empty/masked pixel"}

    return {"ok": True, "properties": properties}


def _fetch_soilgrids(lat: float, lon: float, depth: str) -> dict:
    """
    Returns {'ok': True, 'properties': {...}, 'cached': bool, 'used_offset': bool,
             'sampled_lat': float, 'sampled_lon': float}
    or {'ok': False, 'message': '...'}. Never raises.
    """
    cache_key = (round(lat, 3), round(lon, 3), depth)
    if cache_key in _PROFILE_CACHE:
        return {"ok": True, **_PROFILE_CACHE[cache_key], "cached": True}

    for d_lat, d_lon in OFFSET_FALLBACKS:
        try_lat = round(lat + d_lat, 4)
        try_lon = round(lon + d_lon, 4)
        res = _query_single_point(try_lat, try_lon, depth)

        if res["ok"]:
            payload = {
                "properties": res["properties"],
                "used_offset": (d_lat != 0.0 or d_lon != 0.0),
                "sampled_lat": try_lat,
                "sampled_lon": try_lon,
            }
            _PROFILE_CACHE[cache_key] = payload
            return {"ok": True, **payload, "cached": False}

        # Stop immediately on rate limits, timeouts, or network errors.
        if res.get("fatal"):
            return {"ok": False, "message": res["message"]}

    return {
        "ok": False,
        "message": "SoilGrids has no soil data for this exact location or nearby area "
                   "(it may be heavily urbanized or near water). "
                   "Try a nearby district or enter your lab values below.",
    }


# ----------------------------------------------------------------------------
# Step 2 (optional): Gemini explanation
# ----------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are a soil advisor for Indian chilli farmers. You are given MODELLED regional "
    "soil estimates from the SoilGrids satellite-based dataset (about 250 m resolution). "
    "They are NOT laboratory results, so say that plainly and recommend a proper soil "
    "test. Use ONLY the supplied numbers; never invent values. Total nitrogen is not the "
    "same as plant-available nitrogen, so do not treat it as a fertilizer measure. "
    "General reference for chilli: pH about 6.0 to 7.5 suits most chilli; organic carbon "
    "below about 0.5 percent is low; well-drained loams suit chilli better than heavy "
    "waterlogged clay. Explain what texture, organic carbon, pH and CEC mean for "
    "drainage, water holding and nutrient holding. "
    "SAFETY RULES: Do NOT give fertilizer doses, quantities, NPK ratios or product/brand "
    "names. Only give general soil-management tips (for example adding well-decomposed "
    "organic matter, improving drainage, mulching) and tell the farmer to follow the "
    "local agricultural officer's recommendation after a lab soil test. "
    "Reply with ONE JSON object only (no markdown, no code fences) with exactly these "
    "keys: profile_summary (string), chilli_suitability (string), suitability_level (one "
    "of 'good','fair','challenging'), soil_management_tips (array of exactly 3 short "
    "strings), lab_test_reminder (string). Use simple language a farmer can follow."
)


def _language_instruction(language: str) -> str:
    if language not in SUPPORTED_LANGUAGES or language == "English":
        return ""
    name = SUPPORTED_LANGUAGES[language]
    return (
        f" LANGUAGE RULE: write the text values of profile_summary, chilli_suitability, "
        f"soil_management_tips and lab_test_reminder in {name}, in its native script, "
        f"using simple farmer-friendly words. Keep the JSON keys exactly as specified, in "
        f"English. suitability_level MUST stay exactly one of 'good', 'fair', 'challenging'. "
        f"Keep numbers and units as given."
    )


def _clean_ai(data: dict, model: str, language: str, attempt: int) -> dict:
    level = str(data.get("suitability_level", "")).strip().lower()
    if level not in ALLOWED_SUITABILITY:
        level = "fair"
    tips = data.get("soil_management_tips") or []
    if not isinstance(tips, list):
        tips = [str(tips)]
    return {
        "status": "ok",
        "model": model,
        "language": language,
        "attempts": attempt,
        "profile_summary": str(data.get("profile_summary", "")),
        "chilli_suitability": str(data.get("chilli_suitability", "")),
        "suitability_level": level,
        "soil_management_tips": [str(t) for t in tips][:3],
        "lab_test_reminder": str(data.get("lab_test_reminder", "")),
    }


def _ask_gemini_soil(context: dict, language: str) -> dict:
    """Never raises; returns status 'ok' or 'unavailable'."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "status": "unavailable",
            "message": "GEMINI_API_KEY is not set in backend/.env "
                       "(get a free key at https://aistudio.google.com/apikey)",
        }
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
                return _clean_ai(_extract_json(response.text or ""), model, language, attempt)
            except Exception as exc:
                # Retry only on temporary 503s; everything else goes to the outer handler.
                if _is_gemini_busy(exc) and attempt < GEMINI_MAX_ATTEMPTS:
                    time.sleep(GEMINI_RETRY_DELAY_SECONDS)
                    continue
                raise
    except Exception as exc:
        if _is_gemini_busy(exc):
            return {
                "status": "unavailable",
                "message": "Gemini AI is busy right now (503). "
                           "The SoilGrids estimates are shown; please try again in a minute.",
            }
        return {
            "status": "unavailable",
            "message": f"Gemini AI explanation failed: {exc.__class__.__name__}: {exc}",
        }


# ----------------------------------------------------------------------------
# Public entry point used by main.py
# ----------------------------------------------------------------------------
def get_soilgrids_profile(
    state: str,
    district: Optional[str] = None,
    depth: str = "0-5cm",
    include_ai_summary: bool = False,
    language: str = "English",
) -> dict:
    if depth not in ALLOWED_DEPTHS:
        depth = "0-5cm"
    if language not in SUPPORTED_LANGUAGES:
        language = "English"

    location = _resolve_location(state, district)
    if location is None:
        return {
            "status": "unavailable",
            "message": f"Unknown state '{state}'. Use one of {list(STATE_LOCATIONS)}.",
        }

    fetched = _fetch_soilgrids(location["lat"], location["lon"], depth)
    if not fetched["ok"]:
        return {"status": "unavailable", "message": fetched["message"], "location": location}

    props = fetched["properties"]
    texture = _texture_class(props["sand_percent"], props["silt_percent"], props["clay_percent"])

    notice = (
        "These are satellite/modelled baseline estimates for the region, not "
        "laboratory-tested values for your field. Use your own soil-test report for "
        "decisions, and confirm with your local agricultural officer."
    )
    if fetched.get("used_offset"):
        notice = (
            "Note: The exact town center is masked in SoilGrids, so this uses the nearest "
            f"rural pixel (~11 km away at {fetched['sampled_lat']}, {fetched['sampled_lon']}). "
            + notice
        )

    result = {
        "status": "ok",
        "source": "ISRIC SoilGrids 2.0 (modelled estimate, ~250 m resolution)",
        "data_type": "estimate",
        "fetched_at": _now_iso(),
        "cached": fetched["cached"],
        "used_offset": fetched.get("used_offset", False),
        "location": location,
        "depth": depth,
        "properties": props,
        "texture_class": texture,
        # Only values that map cleanly onto the manual soil form (same units) are offered.
        # Total nitrogen is NOT offered: it is not the same as available N in kg/ha.
        "prefill": {
            "ph": props["ph"],
            "organic_carbon_percent": props["organic_carbon_percent"],
        },
        "notice": notice,
    }

    if include_ai_summary:
        context = {
            "location": {
                "state": state,
                "district": location["district"],
                "place": location["place"],
            },
            "depth": depth,
            "data_type": "modelled estimate (SoilGrids), not lab data",
            "properties": props,
            "texture_class": texture,
        }
        result["ai_summary"] = _ask_gemini_soil(context, language)

    return result