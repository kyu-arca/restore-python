import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from google.genai import types

from app.schemas import (
    GeminiTestResponse,
    PythonDiagnosisRequest,
    PythonPerformanceRequest,
)
from app.services.diagnosis_service import analyze_diagnosis_service
from app.services.performance_service import analyze_performance_service
from app.clients.gemini_client import (
    get_gemini_client,
    get_gemini_model,
    has_gemini_api_key,
)

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

app = FastAPI(
    title="re:store AI Python Server",
    version="0.1.0",
)


@app.get("/config/check")
def check_config():
    return {
        "mode": os.getenv("DIAGNOSIS_LLM_MODE", "mock"),
        "model": get_gemini_model(),
        "hasApiKey": has_gemini_api_key(),
        "fallbackOnError": os.getenv("DIAGNOSIS_FALLBACK_ON_ERROR", "false"),
        "performanceMode": os.getenv(
            "PERFORMANCE_LLM_MODE",
            os.getenv("DIAGNOSIS_LLM_MODE", "mock"),
        ),
    }


@app.get("/llm/test")
def test_gemini():
    client = get_gemini_client()

    response = client.models.generate_content(
        model=get_gemini_model(),
        contents=(
            "다음 JSON 형식으로만 응답하세요. "
            "{\"status\":\"OK\",\"message\":\"Gemini 연결 성공\"}"
        ),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GeminiTestResponse,
            temperature=0,
        ),
    )

    return {
        "model": get_gemini_model(),
        "rawText": response.text,
    }


@app.post("/diagnoses/analyze")
def analyze_diagnosis(request: PythonDiagnosisRequest):
    return analyze_diagnosis_service(request)


@app.post("/performance-trackings/analyze")
def analyze_performance(request: PythonPerformanceRequest):
    return analyze_performance_service(request)
