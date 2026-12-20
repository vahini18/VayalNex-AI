"""
live_market_agent.py
--------------------
Live Market Intelligence + Gemini AI analyst for VayalNex AI (free tier).

Flow (easy to explain in a viva):
1. Fetch today's chilli mandi records from the data.gov.in Agmarknet API.
2. If that fails / is empty, fall back to indicative benchmark ranges and SAY SO.
3. Send the user's inputs + the actual records to Gemini and ask for strict JSON
   in the farmer's selected language.
4. Return both the raw data (with timestamps) and Gemini's analysis.

This module never raises to the caller: every failure is reported in the response.
"""

import json
import os
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv

# Load backend/.env (keys are NEVER hardcoded in source).
load_dotenv(Path(__file__).resolve().parent / ".env")

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"  # Agmarknet daily prices
API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
DEFAULT_MODEL = "gemini-3.5-flash-lite"  # free tier via Google AI Studio
ALLOWED_TRENDS = {"slightly_firm", "stable", "slightly_soft"}
MAX_RECORDS_RETURNED = 30

# Languages the farmer can pick. Keys are what the frontend/API sends;
# values are how we name the language to Gemini.
SUPPORTED_LANGUAGES = {
    "English": "English",
    "Tamil": "Tamil (தமிழ்)",
    "Telugu": "Telugu (తెలుగు)",
    "Kannada": "Kannada (ಕನ್ನಡ)",
    "Marathi": "Marathi (मराठी)",
}

# Gemini free tier sometimes answers 503 UNAVAILABLE when it is busy.
GEMINI_MAX_ATTEMPTS = 2          # first try + one retry
GEMINI_RETRY_DELAY_SECONDS = 2

# Maps the variety shown in the UI to Agmarknet commodity names we try (in order)
# and an optional keyword used to narrow the records by their "variety" field.
VARIETY_CONFIG = {
    "Green Chilli":    {"commodities": ["Green Chilli", "Chilli"],       "keyword": None},
    "Guntur Teja Dry": {"commodities": ["Dry Chillies", "Chilli"],       "keyword": "teja"},
    "Byadgi Dry":      {"commodities": ["Dry Chillies", "Chilli"],       "keyword": "byadgi"},
}

# Indicative fallback ranges in Rs/quintal, used ONLY when live data is unavailable.
FALLBACK_BENCHMARKS = {
    "Green Chilli":    {"min": 3000,  "max": 6000,  "modal": 4500},
    "Guntur Teja Dry": {"min": 12000, "max": 20000, "modal": 16000},
    "Byadgi Dry":      {"min": 15000, "max": 28000, "modal": 21000},
}


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _to_float(value) -> Optional[float]:
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _parse_arrival(text: str) -> Optional[date]:
    """Agmarknet dates look like 'dd/mm/yyyy'."""
    try:
        return datetime.strptime(str(text).strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def _normalise(raw: dict) -> dict:
    """Agmarknet field names vary slightly (e.g. min_price vs min_x0020_price)."""
    def pick(*keys):
        for k in keys:
            if raw.get(k) not in (None, ""):
                return raw[k]
        return None

    return {
        "state": pick("state", "State"),
        "district": pick("district", "District"),
        "market": pick("market", "Market"),
        "commodity": pick("commodity", "Commodity"),
        "variety": pick("variety", "Variety"),
        "arrival_date": pick("arrival_date", "Arrival_Date"),
        "min_price": _to_float(pick("min_price", "min_x0020_price", "Min_Price")),
        "max_price": _to_float(pick("max_price", "max_x0020_price", "Max_Price")),
        "modal_price": _to_float(pick("modal_price", "modal_x0020_price", "Modal_Price")),
    }


# ----------------------------------------------------------------------------
# Step 1: live data from data.gov.in
# ----------------------------------------------------------------------------
def _call_agmarknet(state: str, commodity: str, api_key: str) -> list:
    """Query by commodity with curl-like headers so data.gov.in doesn't stall."""
    commodity_enc = commodity.replace(" ", "%20")
    url = (
        f"{API_URL}?api-key={api_key}&format=json&limit=20"
        f"&filters[commodity]={commodity_enc}"
    )
    headers = {
        "User-Agent": "curl/8.0.0",
        "Accept": "*/*",
    }
    resp = requests.get(url, headers=headers, timeout=(10, 30))
    resp.raise_for_status()
    records = resp.json().get("records", [])

    # Strictly filter by requested state and exclude non-chilli items like fodder
    state_lower = state.strip().lower()
    matched = [
        r for r in records
        if str(r.get("state") or r.get("State") or "").strip().lower() == state_lower
        and "fodder" not in str(r.get("variety") or r.get("Variety") or "").lower()
    ]
    return matched


def fetch_live_records(state: str, variety: str, district: Optional[str]) -> dict:
    """Returns {status, records, fallback_reason, commodity_queried}. Never raises."""
    result = {"status": "fallback_benchmark", "records": [],
              "fallback_reason": None, "commodity_queried": None}

    api_key = os.getenv("DATA_GOV_API_KEY")
    if not api_key:
        result["fallback_reason"] = "DATA_GOV_API_KEY is not set in backend/.env"
        return result

    config = VARIETY_CONFIG[variety]
    try:
        raw_records, used = [], None
        for commodity in config["commodities"]:
            raw_records = _call_agmarknet(state, commodity, api_key)
            if raw_records:
                used = commodity
                break
        result["commodity_queried"] = used or config["commodities"][0]

        records = [_normalise(r) for r in raw_records]
        # Keep only rows that actually carry a price.
        records = [r for r in records if r["modal_price"] is not None]

        # Narrow by variety keyword (Teja / Byadgi) when such rows exist.
        if config["keyword"]:
            narrowed = [r for r in records
                        if config["keyword"] in str(r["variety"] or "").lower()]
            if narrowed:
                records = narrowed

        # Narrow by district when the user gave one and rows exist.
        if district:
            narrowed = [r for r in records
                        if district.strip().lower() in str(r["district"] or "").lower()]
            if narrowed:
                records = narrowed

        if not records:
            result["fallback_reason"] = (
                f"Agmarknet returned no chilli price records for {state} right now"
            )
            return result

        # Newest first.
        records.sort(key=lambda r: _parse_arrival(r["arrival_date"]) or date.min,
                     reverse=True)
        result["status"] = "live"
        result["records"] = records[:MAX_RECORDS_RETURNED]
        return result

    except requests.RequestException as exc:
        result["fallback_reason"] = f"data.gov.in request failed: {exc.__class__.__name__}"
    except Exception as exc:  # defensive: never crash the API
        result["fallback_reason"] = f"Unexpected error reading live data: {exc.__class__.__name__}"
    return result


# ----------------------------------------------------------------------------
# Step 2: Gemini AI analyst
# ----------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are an agricultural market analyst advising Indian chilli farmers. "
    "Use ONLY the data supplied in the user message. Never invent prices, dates, "
    "or market names. Prices are in Rs per quintal. "
    "If the data is a fallback benchmark and not live mandi data, say that plainly "
    "and keep the confidence low. A single day's snapshot cannot prove a trend, so "
    "be modest and explain what the data does and does not show. "
    "Reply with ONE JSON object only (no markdown, no code fences) with exactly "
    "these keys: current_price_summary (string), trend_signal (one of "
    "'slightly_firm', 'stable', 'slightly_soft'), sell_or_hold_advice (string), "
    "key_factors (array of exactly 3 short strings), data_freshness_note (string), "
    "confidence_note (string). Use simple language a farmer can follow."
)


def _language_instruction(language: str) -> str:
    """Extra prompt text telling Gemini which language to write in."""
    if language not in SUPPORTED_LANGUAGES or language == "English":
        return ""
    name = SUPPORTED_LANGUAGES[language]
    return (
        f" LANGUAGE RULE: write the text values of current_price_summary, "
        f"sell_or_hold_advice, key_factors, data_freshness_note and "
        f"confidence_note in {name}, in its native script, using simple "
        f"farmer-friendly words. Keep the JSON keys exactly as specified, in "
        f"English. trend_signal MUST stay exactly one of the English values "
        f"'slightly_firm', 'stable', 'slightly_soft'. Keep numbers, rupee "
        f"amounts, dates and market names as given in the data."
    )


def _is_gemini_busy(exc: Exception) -> bool:
    """True for Gemini '503 UNAVAILABLE' (temporary overload) errors."""
    text = str(exc).upper()
    return getattr(exc, "code", None) == 503 or "503" in text or "UNAVAILABLE" in text


def _extract_json(text: str) -> dict:
    """Parse the model's reply even if it wrapped the JSON in fences or prose."""
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model reply")
    return json.loads(cleaned[start:end + 1])


def _clean_analysis(data: dict, model: str) -> dict:
    trend = data.get("trend_signal")
    if trend not in ALLOWED_TRENDS:
        trend = "stable"
    factors = data.get("key_factors") or []
    if not isinstance(factors, list):
        factors = [str(factors)]
    factors = [str(f) for f in factors][:3]
    return {
        "status": "ok",
        "model": model,
        "current_price_summary": str(data.get("current_price_summary", "")),
        "trend_signal": trend,
        "sell_or_hold_advice": str(data.get("sell_or_hold_advice", "")),
        "key_factors": factors,
        "data_freshness_note": str(data.get("data_freshness_note", "")),
        "confidence_note": str(data.get("confidence_note", "")),
    }


def ask_gemini(context: dict, language: str = "English") -> dict:
    """Send grounded context to Gemini. Never raises; returns status 'ok' or 'unavailable'."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"status": "unavailable",
                "message": "GEMINI_API_KEY is not set in backend/.env "
                           "(get a free key at [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey))"}
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    try:
        # Imported here so the rest of the API still works if the package is missing.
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
                        max_output_tokens=4096,  # Indian scripts use more tokens
                    ),
                )
                analysis = _clean_analysis(_extract_json(response.text or ""), model)
                analysis["language"] = language
                analysis["attempts"] = attempt
                return analysis
            except Exception as exc:
                # Retry only on temporary 503s; anything else goes to the outer handler.
                if _is_gemini_busy(exc) and attempt < GEMINI_MAX_ATTEMPTS:
                    time.sleep(GEMINI_RETRY_DELAY_SECONDS)
                    continue
                raise
    except Exception as exc:
        if _is_gemini_busy(exc):
            return {"status": "unavailable",
                    "message": "Gemini AI is busy right now (503). "
                               "Live mandi prices are shown below; please try again in a minute."}
        return {"status": "unavailable",
                "message": f"Gemini AI analysis failed: {exc.__class__.__name__}: {exc}"}


# ----------------------------------------------------------------------------
# Public entry point used by main.py
# ----------------------------------------------------------------------------
def get_live_market_analysis(state: str, variety: str, horizon_days: int,
                             district: Optional[str] = None,
                             crop_stage: Optional[str] = None,
                             language: str = "English") -> dict:
    fetched_at = _now_iso()
    today = date.today().isoformat()
    if language not in SUPPORTED_LANGUAGES:
        language = "English"

    if variety not in VARIETY_CONFIG:
        return {
            "live_mandi_data": {
                "data_status": "error", "fetched_at": fetched_at,
                "error": f"Unknown variety '{variety}'. Use one of {list(VARIETY_CONFIG)}",
                "records": [],
            },
            "gemini_analysis": {"status": "unavailable", "message": "Invalid input"},
        }

    live = fetch_live_records(state, variety, district)
    records = live["records"]
    arrival_dates = sorted({r["arrival_date"] for r in records if r["arrival_date"]},
                           key=lambda d: _parse_arrival(d) or date.min, reverse=True)

    market_data = {
        "data_status": live["status"],
        "source": ("data.gov.in Agmarknet (official daily mandi prices)"
                   if live["status"] == "live" else "Indicative benchmark (NOT live)"),
        "fetched_at": fetched_at,
        "state": state,
        "district": district,
        "variety": variety,
        "commodity_queried": live["commodity_queried"],
        "record_count": len(records),
        "arrival_dates": arrival_dates,
        "latest_arrival_date": arrival_dates[0] if arrival_dates else None,
        "fallback_reason": live["fallback_reason"],
        "records": records,
    }

    if live["status"] == "live":
        prices = [r["modal_price"] for r in records]
        market_data["summary_stats"] = {
            "modal_price_min": min(prices),
            "modal_price_max": max(prices),
            "modal_price_avg": round(sum(prices) / len(prices), 1),
        }
        latest = _parse_arrival(market_data["latest_arrival_date"])
        if latest and (date.today() - latest).days > 7:
            market_data["staleness_warning"] = (
                f"Newest record is {(date.today() - latest).days} days old."
            )
    else:
        market_data["benchmark"] = FALLBACK_BENCHMARKS[variety]

    context = {
        "todays_date": today,
        "response_language": language,
        "farmer_inputs": {
            "state": state, "district": district, "variety": variety,
            "planning_horizon_days": horizon_days, "crop_stage": crop_stage,
        },
        "market_data": market_data,
    }

    return {"live_mandi_data": market_data, "gemini_analysis": ask_gemini(context, language)}