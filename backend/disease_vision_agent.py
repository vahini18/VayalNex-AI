"""
disease_vision_agent.py
-----------------------
Gemini Vision "second opinion" for chilli leaf photos (free tier).

Flow (easy to explain in a viva):
1. The TensorFlow MobileNetV2 model gives its top-3 predictions (existing endpoint).
2. The SAME photo + those predictions are sent to Gemini Vision.
3. Gemini returns strict JSON: what it sees, whether it agrees with the model,
   a severity level, and safe first-aid steps, in the farmer's language.

This module never raises to the caller: every failure is reported as
{"status": "unavailable", "message": "..."} so the UI can still show the
TensorFlow result.
"""

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv

# Reuse the shared Gemini settings and helpers from the market module.
from live_market_agent import (
    DEFAULT_MODEL,
    GEMINI_MAX_ATTEMPTS,
    GEMINI_RETRY_DELAY_SECONDS,
    SUPPORTED_LANGUAGES,
    _extract_json,
    _is_gemini_busy,
)

load_dotenv(Path(__file__).resolve().parent / ".env")

# Enums that must stay in English so UI badges never break.
ALLOWED_AGREEMENT = {"agree", "partial", "disagree", "unclear"}
ALLOWED_SEVERITY = {"healthy", "low", "moderate", "high"}

SYSTEM_PROMPT = (
    "You are a plant-health assistant giving a SECOND OPINION on a photo of a chilli "
    "(Capsicum) leaf for an Indian farmer. A separate image-classification model has "
    "already given its top predictions (provided as text); treat them as another "
    "opinion, not as the truth. Look carefully at the image and describe only what is "
    "actually visible (spots, colour, curling, mildew, holes, pests). A single photo "
    "cannot confirm a diagnosis, so be modest. "
    "If the image is not a chilli leaf, or is too blurry or dark to judge, set "
    "is_chilli_leaf to false (or agrees_with_model to 'unclear') and say so plainly. "
    "SAFETY RULES: Do NOT name pesticide brands and do NOT give doses or mixing ratios. "
    "first_aid_steps must be safe organic or cultural first steps only (for example "
    "removing badly affected leaves, avoiding overhead watering, improving spacing and "
    "airflow, field hygiene, isolating affected plants). For any chemical control, tell "
    "the farmer to follow the product label and ask the local agricultural officer. "
    "Reply with ONE JSON object only (no markdown, no code fences) with exactly these "
    "keys: is_chilli_leaf (boolean), visual_symptoms (string), second_opinion_summary "
    "(string), agrees_with_model (one of 'agree','partial','disagree','unclear'), "
    "severity_level (one of 'healthy','low','moderate','high'), first_aid_steps (array "
    "of exactly 3 short strings), when_to_consult_expert (string). "
    "Use simple language a farmer can follow."
)


def _language_instruction(language: str) -> str:
    if language not in SUPPORTED_LANGUAGES or language == "English":
        return ""
    name = SUPPORTED_LANGUAGES[language]
    return (
        f" LANGUAGE RULE: write the text values of visual_symptoms, "
        f"second_opinion_summary, first_aid_steps and when_to_consult_expert in {name}, "
        f"in its native script, using simple farmer-friendly words. Keep the JSON keys "
        f"exactly as specified, in English. agrees_with_model and severity_level MUST "
        f"stay exactly one of the English values listed above. Keep disease names "
        f"understandable (you may add the English name in brackets)."
    )


def _format_model_predictions(tf_predictions) -> str:
    """Turn the TensorFlow top-3 list into a short text block for the prompt."""
    lines = []
    if isinstance(tf_predictions, list):
        for item in tf_predictions[:3]:
            if isinstance(item, dict) and item.get("class_name"):
                lines.append(f"- {item['class_name']}: {item.get('confidence_percent', 'n/a')}%")
    if not lines:
        return "No classification-model predictions were provided."
    return "Classification model top predictions:\n" + "\n".join(lines)


def _clean_result(data: dict, model: str, language: str, attempt: int) -> dict:
    """Validate Gemini's JSON so the UI always gets safe values."""
    agrees = str(data.get("agrees_with_model", "")).strip().lower()
    if agrees not in ALLOWED_AGREEMENT:
        agrees = "unclear"
    severity = str(data.get("severity_level", "")).strip().lower()
    if severity not in ALLOWED_SEVERITY:
        severity = "moderate"

    is_leaf = data.get("is_chilli_leaf")
    if isinstance(is_leaf, str):
        is_leaf = is_leaf.strip().lower() == "true"
    is_leaf = bool(is_leaf)
    if not is_leaf:
        agrees = "unclear"  # cannot agree/disagree about a non-chilli image

    steps = data.get("first_aid_steps") or []
    if not isinstance(steps, list):
        steps = [str(steps)]

    return {
        "status": "ok",
        "model": model,
        "language": language,
        "attempts": attempt,
        "is_chilli_leaf": is_leaf,
        "visual_symptoms": str(data.get("visual_symptoms", "")),
        "second_opinion_summary": str(data.get("second_opinion_summary", "")),
        "agrees_with_model": agrees,
        "severity_level": severity,
        "first_aid_steps": [str(s) for s in steps][:3],
        "when_to_consult_expert": str(data.get("when_to_consult_expert", "")),
        "notice": (
            "AI second opinion from a single photo. It is not a confirmed diagnosis. "
            "Verify with a qualified agricultural officer before any chemical treatment."
        ),
    }


def analyse_leaf_with_gemini(image_bytes: bytes, mime_type: str,
                             tf_predictions=None, language: str = "English") -> dict:
    """Send the leaf photo + model predictions to Gemini Vision. Never raises."""
    if language not in SUPPORTED_LANGUAGES:
        language = "English"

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

        # Contents = the raw image bytes + a short text block with the model's predictions.
        contents = [
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            _format_model_predictions(tf_predictions),
        ]

        for attempt in range(1, GEMINI_MAX_ATTEMPTS + 1):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        temperature=0.2,
                        max_output_tokens=4096,  # Indian scripts use more tokens
                    ),
                )
                return _clean_result(_extract_json(response.text or ""), model, language, attempt)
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
                               "The TensorFlow result is still valid; please try again in a minute."}
        return {"status": "unavailable",
                "message": f"Gemini Vision analysis failed: {exc.__class__.__name__}: {exc}"}
