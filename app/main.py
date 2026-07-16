import logging
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google.genai import types

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

from app.clients.gemini_client import (  # noqa: E402
    get_gemini_client,
    get_gemini_model,
    parse_llm_json,
)
from app.prompt_catalog import validate_prompt_catalog  # noqa: E402
from app.schemas import (  # noqa: E402
    GeminiTestResponse,
    PythonDiagnosisRequest,
    PythonDiagnosisResponse,
    PythonPerformanceRequest,
    PythonPerformanceResponse,
)
from app.services.diagnosis_service import analyze_diagnosis_service  # noqa: E402
from app.services.performance_service import analyze_performance_service  # noqa: E402
from app.settings import (  # noqa: E402
    LlmConfigurationError,
    get_configuration_issues,
    get_gemini_settings,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    catalog_errors = validate_prompt_catalog(BASE_DIR / "prompts")
    if catalog_errors:
        raise RuntimeError("Prompt catalog validation failed: " + " | ".join(catalog_errors))

    issues = get_configuration_issues()
    if issues:
        logger.warning("Gemini configuration is not ready: %s", "; ".join(issues))
    else:
        logger.info("Gemini configuration and 25-category prompt catalog are ready")

    yield


app = FastAPI(
    title="re:store AI Python Server",
    version="0.2.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"status": "UP"}


@app.get("/config/check")
def check_config():
    settings = get_gemini_settings()
    issues = get_configuration_issues()
    return {
        "ready": not issues,
        "diagnosisMode": settings.diagnosis_mode,
        "performanceMode": settings.performance_mode,
        "model": settings.model,
        "hasApiKey": settings.has_api_key,
        "issues": issues,
    }


@app.get("/llm/test", response_model=GeminiTestResponse)
def test_gemini():
    try:
        client = get_gemini_client("diagnosis")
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
        parsed = parse_llm_json(response.text or "")
        return GeminiTestResponse.model_validate(parsed)
    except LlmConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Gemini connection test failed")
        raise HTTPException(
            status_code=502,
            detail=f"Gemini connection test failed: {type(error).__name__}: {error}",
        ) from error


@app.post("/diagnoses/analyze", response_model=PythonDiagnosisResponse)
def analyze_diagnosis(request: PythonDiagnosisRequest):
    return analyze_diagnosis_service(request)


@app.post("/performance-trackings/analyze", response_model=PythonPerformanceResponse)
def analyze_performance(request: PythonPerformanceRequest):
    return analyze_performance_service(request)
