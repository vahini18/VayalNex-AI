"""
soil_ai_agent.py
----------------
Optional Gemini AI explanation for a farmer's MANUAL soil-test report
(the rule-based output from soil_rules.py).

Never raises: returns {"status": "unavailable", "message": "..."} on failure
so the rule-based report always renders.
"""

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from live_market_agent import (
    DEFAULT_MODEL,
    GEMINI_MAX_ATTEMPTS,
    GEMINI_RETRY_DELAY_SECONDS,
    SUPPORTED_LANGUAGES,
    _extract_json,
    _is_gemini_busy,
)

load_dotenv(Path(__file__).resolve().parent / ".env")

ALLOWED_SUITABILITY = {"good", "fair", "challenging"}

SYSTEM_PROMPT = (
    "You are an agronomy advisor for Indian chilli farmers. You are given a farmer's "
    "own lab soil-test report and the deterministic rule-based findings computed from it. "
    "Use ONLY the supplied numbers and findings; never invent values. Explain in plain, "
    "farmer-friendly words what the pH, NPK, organic carbon, and EC/micronutrients mean "
    "for chilli growth, root health, drainage, and nutrient uptake. "
    "SAFETY RULES: Do NOT invent pesticide or fertilizer brand names or exact chemical "
    "dosages. Give general, practical soil-management steps (e.g. well-decomposed organic "
    "matter, balanced nutrition, drainage, mulching) and advise confirming exact doses "
    "with the local agricultural officer. "
    "Reply with ONE JSON object only (no markdown, no code fences) with exactly these "
    "keys: report_summary (string), chilli_suitability (string), suitability_level (one "
    "of 'good','fair','challenging'), action_steps (array of exactly 3 short strings), "
    "officer_reminder (string)."
)


def _language_instruction(language: str) -> str:
    if language not in SUPPORTED_LANGUAGES or language == "English":
        return ""
    name = SUPPORTED_LANGUAGES[language]
    return (
        f" LANGUAGE RULE: write the text values of report_summary, chilli_suitability, "
        f"action_steps and officer_reminder in {name}, in its native script, using simple "
        f"farmer-friendly words. Keep JSON keys in English. suitability_level MUST stay "
        f"exactly one of 'good', 'fair', 'challenging'. Keep numbers and units as given."
    )


def _clean_ai(data: dict, model: str, language: str, attempt: int) -> dict:
    level = str(data.get("suitability_level", "")).strip().lower()
    if level not in ALLOWED_SUITABILITY:
        level = "fair"
    steps = data.get("action_steps") or []
    if not isinstance(steps, list):
        steps = [str(steps)]
    return {
        "status": "ok",
        "model": model,
        "language": language,
        "attempts": attempt,
        "report_summary": str(data.get("report_summary", "")),
        "chilli_suitability": str(data.get("chilli_suitability", "")),
        "suitability_level": level,
        "action_steps": [str(s) for s in steps][:3],
        "officer_reminder": str(data.get("officer_reminder", "")),
    }


def explain_soil_report(
    soil_input: dict, rule_result: dict, language: str = "English"
) -> dict:
    if language not in SUPPORTED_LANGUAGES:
        language = "English"

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "status": "unavailable",
            "message": "GEMINI_API_KEY is not set in backend/.env",
        }

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    context = {
        "data_type": "farmer lab soil-test report + rule-based evaluation",
        "soil_input": soil_input,
        "rule_based_report": rule_result,
    }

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
                return _clean_ai(
                    _extract_json(response.text or ""), model, language, attempt
                )
            except Exception as exc:
                if _is_gemini_busy(exc) and attempt < GEMINI_MAX_ATTEMPTS:
                    time.sleep(GEMINI_RETRY_DELAY_SECONDS)
                    continue
                raise
    except Exception as exc:
        if _is_gemini_busy(exc):
            return {
                "status": "unavailable",
                "message": "Gemini AI is busy right now (503). "
                "Your rule-based soil report is shown above.",
            }
        return {
            "status": "unavailable",
            "message": f"Gemini AI explanation failed: {exc.__class__.__name__}: {exc}",
        }

    ALLOWED_REPORT_MIMES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}

REPORT_EXTRACT_PROMPT = (
    "You are an agronomy assistant reading a farmer's uploaded soil-test laboratory report "
    "(image or PDF). Extract ONLY values that are clearly printed on the report and match "
    "these units: ph (0-14), ec_ds_m (dS/m), organic_carbon_percent (%), "
    "nitrogen_kg_ha (kg/ha), phosphorus_kg_ha (kg/ha), potassium_kg_ha (kg/ha). "
    "If a value is missing, unclear, or uses a different unit you cannot safely convert, "
    "set it to null. NEVER guess or invent numbers. "
    "Also provide a plain, farmer-friendly explanation for Indian chilli cultivation "
    "based strictly on what is readable on the report. "
    "SAFETY RULES: Do NOT invent fertilizer/pesticide brand names or exact chemical doses. "
    "Advise the farmer to double-check the extracted numbers against their paper report "
    "and confirm final decisions with their local agricultural officer. "
    "Reply with ONE JSON object only (no markdown, no code fences) with exactly these "
    "keys: extracted (object with keys ph, ec_ds_m, organic_carbon_percent, "
    "nitrogen_kg_ha, phosphorus_kg_ha, potassium_kg_ha — each a number or null), "
    "report_summary (string), chilli_suitability (string), suitability_level (one of "
    "'good','fair','challenging'), action_steps (array of exactly 3 short strings), "
    "officer_reminder (string)."
)


def _clean_number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
        return round(num, 3) if num >= 0 else None
    except (TypeError, ValueError):
        return None

ALLOWED_REPORT_MIMES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}

def extract_and_explain_soil_report(
    file_bytes: bytes, mime_type: str, language: str = "English"
) -> dict:
    if mime_type not in ALLOWED_REPORT_MIMES:
        return {"status": "unavailable", "message": "Unsupported report file type."}
    if language not in SUPPORTED_LANGUAGES:
        language = "English"

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "status": "unavailable",
            "message": "GEMINI_API_KEY is not set in backend/.env",
        }

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        system_prompt = REPORT_EXTRACT_PROMPT + _language_instruction(language)

        for attempt in range(1, GEMINI_MAX_ATTEMPTS + 1):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=[
                        types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                        "Extract the soil-test values and explain this report for a chilli farmer.",
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        temperature=0.1,
                        max_output_tokens=4096,
                    ),
                )
                data = _extract_json(response.text or "")
                raw_ext = data.get("extracted") or {}
                extracted = {
                    "ph": _clean_number(raw_ext.get("ph")),
                    "ec_ds_m": _clean_number(raw_ext.get("ec_ds_m")),
                    "organic_carbon_percent": _clean_number(raw_ext.get("organic_carbon_percent")),
                    "nitrogen_kg_ha": _clean_number(raw_ext.get("nitrogen_kg_ha")),
                    "phosphorus_kg_ha": _clean_number(raw_ext.get("phosphorus_kg_ha")),
                    "potassium_kg_ha": _clean_number(raw_ext.get("potassium_kg_ha")),
                }
                cleaned = _clean_ai(data, model, language, attempt)
                cleaned["extracted"] = extracted
                return cleaned
            except Exception as exc:
                if _is_gemini_busy(exc) and attempt < GEMINI_MAX_ATTEMPTS:
                    time.sleep(GEMINI_RETRY_DELAY_SECONDS)
                    continue
                raise
    except Exception as exc:
        if _is_gemini_busy(exc):
            return {
                "status": "unavailable",
                "message": "Gemini AI is busy right now (503). Please try again in a minute.",
            }
        return {
            "status": "unavailable",
            "message": f"Could not read report with Gemini: {exc.__class__.__name__}: {exc}",
        }