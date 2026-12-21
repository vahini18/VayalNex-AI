"""
cultivation_ai_agent.py
-----------------------
Optional Gemini AI advisory for the Chilli Cultivation Planner.
Builds a personalized stage-by-stage action plan using:
- Deterministic schedule from cultivation_rules.py
- Location (state + Tamil Nadu district)
- Optional live weather context from weather_agent.py
- Optional soil status summary from Soil Intelligence

Never raises: returns {"status": "unavailable", "message": "..."} on failure
so the rule-based cultivation timeline always works.
"""

import json
import os
import time
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from live_market_agent import (
    DEFAULT_MODEL,
    GEMINI_MAX_ATTEMPTS,
    GEMINI_RETRY_DELAY_SECONDS,
    SUPPORTED_LANGUAGES,
    _extract_json,
    _is_gemini_busy,
)
from weather_agent import get_live_weather_advisory

load_dotenv(Path(__file__).resolve().parent / ".env")

ALLOWED_PRIORITY = {"low", "medium", "high"}

SYSTEM_PROMPT = (
    "You are an experienced chilli agronomy advisor for Indian farmers. You are given a "
    "deterministic cultivation schedule (sowing date, days since sowing, current growth "
    "stage, harvest window), optional location/weather forecast, and an optional soil "
    "summary. Give practical, stage-specific advice tailored to this exact day and "
    "variety. Use ONLY the supplied facts; never invent weather numbers or soil values. "
    "SAFETY RULES: Do NOT invent pesticide or fertilizer brand names or exact chemical "
    "dosages. Recommend general field practices (irrigation timing, mulching, drainage, "
    "pest scouting, shading, picking hygiene) and advise confirming exact inputs with the "
    "local agricultural officer. "
    "Reply with ONE JSON object only (no markdown, no code fences) with exactly these "
    "keys: stage_summary (string), care_priority (one of 'low','medium','high'), "
    "this_week_actions (array of exactly 4 short strings), weather_tip (string), "
    "risk_watch (array of exactly 2 short strings), harvest_advice (string), "
    "officer_reminder (string)."
)


def _language_instruction(language: str) -> str:
    if language not in SUPPORTED_LANGUAGES or language == "English":
        return ""
    name = SUPPORTED_LANGUAGES[language]
    return (
        f" LANGUAGE RULE: write the text values of stage_summary, this_week_actions, "
        f"weather_tip, risk_watch, harvest_advice and officer_reminder in {name}, in its "
        f"native script, using simple farmer-friendly words. Keep JSON keys in English. "
        f"care_priority MUST stay exactly one of 'low', 'medium', 'high'. "
        f"Keep numbers and units as given."
    )


def _clean_ai(data: dict, model: str, language: str, attempt: int) -> dict:
    priority = str(data.get("care_priority", "")).strip().lower()
    if priority not in ALLOWED_PRIORITY:
        priority = "medium"
    actions = data.get("this_week_actions") or []
    if not isinstance(actions, list):
        actions = [str(actions)]
    risks = data.get("risk_watch") or []
    if not isinstance(risks, list):
        risks = [str(risks)]
    return {
        "status": "ok",
        "model": model,
        "language": language,
        "attempts": attempt,
        "stage_summary": str(data.get("stage_summary", "")),
        "care_priority": priority,
        "this_week_actions": [str(a) for a in actions][:4],
        "weather_tip": str(data.get("weather_tip", "")),
        "risk_watch": [str(r) for r in risks][:2],
        "harvest_advice": str(data.get("harvest_advice", "")),
        "officer_reminder": str(data.get("officer_reminder", "")),
    }


def build_cultivation_ai_advisory(
    plan: dict,
    state: Optional[str] = None,
    district: Optional[str] = None,
    language: str = "English",
) -> dict:
    if language not in SUPPORTED_LANGUAGES:
        language = "English"

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "status": "unavailable",
            "message": "GEMINI_API_KEY is not set in backend/.env",
        }

    # Optionally enrich with live weather if a state is provided.
    weather_context = None
    if state:
        try:
            variety_label = "Green Chilli" if plan.get("variety_type") == "green" else "Guntur Teja Dry"
            w = get_live_weather_advisory(
                state=state,
                variety=variety_label,
                language="English",
                district=district,
            )
            if isinstance(w, dict) and w.get("status") == "ok":
                weather_context = {
                    "location": w.get("location"),
                    "summary": w.get("weather_summary") or w.get("forecast_summary"),
                    "spray_advisory": w.get("spray_advisory"),
                }
        except Exception:
            weather_context = None

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    context = {
        "plan": {
            "variety_type": plan.get("variety_type"),
            "sowing_date": plan.get("sowing_date"),
            "reference_date": plan.get("reference_date"),
            "days_since_sowing": plan.get("days_since_sowing"),
            "current_stage": plan.get("current_stage"),
            "harvest_plan": plan.get("harvest_plan"),
            "soil_integration_note": plan.get("soil_integration_note"),
        },
        "location": {"state": state, "district": district} if state else None,
        "live_weather": weather_context,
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
                "Your cultivation timeline is shown above.",
            }
        return {
            "status": "unavailable",
            "message": f"Gemini AI advisory failed: {exc.__class__.__name__}: {exc}",
        }