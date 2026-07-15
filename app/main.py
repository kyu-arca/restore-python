import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google.genai import types

from app.clients.gemini_client import (
    get_gemini_client,
    get_gemini_model,
    has_gemini_api_key,
)
from app.schemas import (
    GeminiTestResponse,
    PythonDiagnosisRequest,
    PythonPerformanceRequest,
)
from app.services.diagnosis_service import analyze_diagnosis_service
from app.services.performance_service import analyze_performance_service

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    level=os.getenv("APP_LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="re:store AI Python Server",
    version="0.2.0",
)


def _diagnosis_mode() -> str:
    return os.getenv("DIAGNOSIS_LLM_MODE", "gemini").strip().lower()


def _performance_mode() -> str:
    return os.getenv("PERFORMANCE_LLM_MODE", _diagnosis_mode()).strip().lower()


@app.get("/health")
def health():
    return {"status": "UP"}


@app.get("/config/check")
def check_config():
    return {
        "diagnosisMode": _diagnosis_mode(),
        "performanceMode": _performance_mode(),
        "model": get_gemini_model(),
        "hasApiKey": has_gemini_api_key(),
    }


@app.get("/llm/test")
def test_gemini():
    try:
        client = get_gemini_client()
        response = client.models.generate_content(
            model=get_gemini_model(),
            contents=(
                "다음 JSON 형식으로만 응답하세요. "
                '{"status":"OK","message":"Gemini 연결 성공"}'
            ),
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiTestResponse,
                temperature=0,
            ),
        )
        parsed = GeminiTestResponse.model_validate_json(response.text or "{}")
        return {
            "model": get_gemini_model(),
            "status": parsed.status,
            "message": parsed.message,
        }
    except Exception as error:
        logger.exception("Gemini connection test failed")
        raise HTTPException(
            status_code=503,
            detail="Gemini 연결을 확인할 수 없습니다. Python 서버 설정을 확인해 주세요.",
        ) from error


@app.post("/diagnoses/analyze")
def analyze_diagnosis(request: PythonDiagnosisRequest):
    return analyze_diagnosis_service(request)


@app.post("/performance-trackings/analyze")
def analyze_performance(request: PythonPerformanceRequest):
    return analyze_performance_service(request)
