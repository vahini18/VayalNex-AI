import io
import json
from datetime import date
from pathlib import Path
from typing import Literal, Optional

import numpy as np
import tensorflow as tf
from PIL import Image, UnidentifiedImageError
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from soil_rules import analyse_soil
from cultivation_ai_agent import build_cultivation_ai_advisory
from cultivation_rules import build_cultivation_plan
from market_intelligence import MARKET_BENCHMARKS, generate_market_forecast
from live_market_agent import get_live_market_analysis
from weather_agent import get_live_weather_advisory
from disease_vision_agent import analyse_leaf_with_gemini
from soilgrids_agent import get_soilgrids_profile
from soil_ai_agent import explain_soil_report
from soil_ai_agent import explain_soil_report, extract_and_explain_soil_report

BASE_DIR = Path(__file__).parent
MODEL_PATH = BASE_DIR / "models" / "chilli_disease_model.keras"
LABELS_PATH = BASE_DIR / "models" / "class_labels.json"

IMAGE_SIZE = (160, 160)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

app = FastAPI(
    title="VayalNex AI",
    description="Integrated Farmer Decision Support for chilli",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the trained model once when the API starts.
model = None
class_labels = {}


@app.on_event("startup")
def load_disease_model():
    global model, class_labels

    if not MODEL_PATH.is_file() or not LABELS_PATH.is_file():
        raise RuntimeError(
            "Disease model or class_labels.json is missing."
        )

    model = tf.keras.models.load_model(MODEL_PATH)

    with open(LABELS_PATH, "r", encoding="utf-8") as file:
        class_labels = json.load(file)


@app.get("/")
def home():
    return {
        "project": "VayalNex AI",
        "crop": "Chilli",
        "status": "Backend running",
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "disease_model_loaded": model is not None,
    }


@app.post("/api/disease/predict")
async def predict_disease(file: UploadFile = File(...)):
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Disease model is not loaded.",
        )

    allowed_types = {"image/jpeg", "image/png", "image/webp"}

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail="Upload a JPG, PNG, or WEBP image.",
        )

    contents = await file.read(MAX_FILE_SIZE + 1)
    await file.close()

    if not contents:
        raise HTTPException(status_code=400, detail="The file is empty.")

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image size must be 10 MB or less.",
        )

    try:
        with Image.open(io.BytesIO(contents)) as source:
            source.verify()

        with Image.open(io.BytesIO(contents)) as source:
            image = source.convert("RGB")
            image = image.resize(IMAGE_SIZE)
            image_array = np.asarray(image, dtype=np.float32)

    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid supported image.",
        )

    # Must match preprocessing used during training.
    image_array = tf.keras.applications.mobilenet_v2.preprocess_input(
        image_array
    )
    image_array = np.expand_dims(image_array, axis=0)

    probabilities = model.predict(image_array, verbose=0)[0]
    top_indices = np.argsort(probabilities)[::-1][:3]

    predicted_index = int(top_indices[0])
    confidence = float(probabilities[predicted_index])

    return {
        "crop": "chilli",
        "predicted_class": class_labels[str(predicted_index)],
        "confidence": round(confidence, 4),
        "confidence_percent": round(confidence * 100, 2),
        "top_predictions": [
            {
                "class_name": class_labels[str(int(index))],
                "confidence_percent": round(
                    float(probabilities[index]) * 100, 2
                ),
            }
            for index in top_indices
        ],
        "notice": (
            "This is an experimental model prediction, not a confirmed "
            "diagnosis. Verify results with a qualified agricultural expert."
        ),
    }


class SoilAnalysisRequest(BaseModel):
    ph: Optional[float] = Field(default=None, ge=0, le=14)
    ec_ds_m: Optional[float] = Field(default=None, ge=0)
    organic_carbon_percent: Optional[float] = Field(default=None, ge=0)
    nitrogen_kg_ha: Optional[float] = Field(default=None, ge=0)
    phosphorus_kg_ha: Optional[float] = Field(default=None, ge=0)
    potassium_kg_ha: Optional[float] = Field(default=None, ge=0)

    ec_method: Optional[str] = None
    npk_reference: Optional[str] = None

    include_ai_summary: bool = False
    language: Literal["English", "Tamil", "Telugu", "Kannada", "Marathi"] = "English"


@app.post("/api/soil/analyse")
async def soil_analysis(request: SoilAnalysisRequest):
    soil_input = request.model_dump(exclude={"include_ai_summary", "language"})
    try:
        result = analyse_soil(**soil_input)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    if request.include_ai_summary:
        result["ai_summary"] = await run_in_threadpool(
            explain_soil_report,
            soil_input,
            result,
            request.language,
        )

    return result


class CultivationPlanRequest(BaseModel):
    sowing_date: date
    variety_type: Literal["green", "dry"] = "green"
    soil_status_summary: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    include_ai_summary: bool = False
    language: Literal["English", "Tamil", "Telugu", "Kannada", "Marathi"] = "English"


@app.post("/api/cultivation/plan")
async def cultivation_plan(request: CultivationPlanRequest):
    result = build_cultivation_plan(
        sowing_date=request.sowing_date,
        variety_type=request.variety_type,
        soil_status_summary=request.soil_status_summary,
    )
    if request.include_ai_summary:
        result["ai_summary"] = await run_in_threadpool(
            build_cultivation_ai_advisory,
            result,
            request.state,
            request.district,
            request.language,
        )
    return result


class MarketForecastRequest(BaseModel):
    variety_key: Literal["dry_guntur_teja", "dry_byadgi", "green_tn_wholesale"] = "green_tn_wholesale"
    horizon_days: int = Field(default=30, ge=7, le=90)
    custom_current_price: Optional[float] = Field(default=None, gt=0)


@app.get("/api/market/benchmarks")
def market_benchmarks():
    return MARKET_BENCHMARKS


@app.post("/api/market/forecast")
def market_forecast(request: MarketForecastRequest):
    return generate_market_forecast(
        variety_key=request.variety_key,
        horizon_days=request.horizon_days,
        custom_current_price=request.custom_current_price,
    )


class LiveMarketRequest(BaseModel):
    state: str
    variety: str  # "Green Chilli" | "Guntur Teja Dry" | "Byadgi Dry"
    horizon_days: int = Field(30, ge=7, le=90)
    district: Optional[str] = None
    crop_stage: Optional[str] = None
    language: Literal["English", "Tamil", "Telugu", "Kannada", "Marathi"] = "English"


@app.post("/api/market/live-ai-analysis")
def live_ai_analysis(req: LiveMarketRequest):
    return get_live_market_analysis(
        state=req.state,
        variety=req.variety,
        horizon_days=req.horizon_days,
        district=req.district,
        crop_stage=req.crop_stage,
        language=req.language,
    )


# ---------------- Upgrade #2: live weather + spray advisory ----------------
class WeatherAdvisoryRequest(BaseModel):
    state: str
    variety: str  # "Green Chilli" | "Guntur Teja Dry" | "Byadgi Dry"
    language: Literal["English", "Tamil", "Telugu", "Kannada", "Marathi"] = "English"
    district: Optional[str] = None


@app.post("/api/weather/live-advisory")
def weather_live_advisory(req: WeatherAdvisoryRequest):
    return get_live_weather_advisory(
        state=req.state,
        variety=req.variety,
        language=req.language,
        district=req.district,
    )


# ---------------- Upgrade #3: Gemini Vision second opinion ----------------
# Pillow reports the real format of the file; we map it to the MIME type Gemini needs.
PIL_FORMAT_TO_MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


@app.post("/api/disease/vision-analyse")
async def disease_vision_analyse(
    file: UploadFile = File(...),
    tf_predictions: str = Form("[]"),   # JSON text of the TensorFlow top-3 list
    language: str = Form("English"),    # unknown values fall back to English in the agent
):
    contents = await file.read(MAX_FILE_SIZE + 1)
    await file.close()

    if not contents:
        raise HTTPException(status_code=400, detail="The file is empty.")
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Image size must be 10 MB or less.")

    # Verify it is a real image and detect its true format (JPEG / PNG / WEBP only).
    try:
        with Image.open(io.BytesIO(contents)) as source:
            source.verify()
            image_format = source.format
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid supported image.")

    mime_type = PIL_FORMAT_TO_MIME.get(image_format)
    if mime_type is None:
        raise HTTPException(status_code=415, detail="Upload a JPG, PNG, or WEBP image.")

    # Bad or missing predictions are not fatal; Gemini simply gets no model opinion.
    try:
        predictions = json.loads(tf_predictions)
    except json.JSONDecodeError:
        predictions = []

    # Gemini call can sleep/retry, so run it in a worker thread instead of blocking the event loop.
    return await run_in_threadpool(
        analyse_leaf_with_gemini, contents, mime_type, predictions, language
    )


# ---------------- Upgrade #4: SoilGrids live soil profile ----------------
class SoilGridsRequest(BaseModel):
    state: str
    district: Optional[str] = None
    depth: str = "0-5cm"
    include_ai_summary: bool = False
    language: str = "English"


@app.post("/api/soil/soilgrids-profile")
async def soilgrids_profile(req: SoilGridsRequest):
    return await run_in_threadpool(
        get_soilgrids_profile,
        req.state,
        req.district,
        req.depth,
        req.include_ai_summary,
        req.language,
    )
@app.post("/api/soil/read-report")
async def read_soil_report(
    file: UploadFile = File(...),
    language: str = Form("English"),
):
    allowed_types = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail="Upload a JPG, PNG, WEBP, or PDF soil report.",
        )

    contents = await file.read(MAX_FILE_SIZE + 1)
    await file.close()

    if not contents:
        raise HTTPException(status_code=400, detail="The file is empty.")
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Report size must be 10 MB or less.")

    return await run_in_threadpool(
        extract_and_explain_soil_report,
        contents,
        file.content_type,
        language,
    )