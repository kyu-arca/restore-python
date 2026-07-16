import json
import logging
from pathlib import Path

from fastapi import HTTPException
from google.genai import types

from app.clients.gemini_client import (
    get_gemini_client,
    get_gemini_model,
    parse_llm_json,
)
from app.schemas import (
    GeminiPerformanceResponseSchema,
    PythonPerformanceRequest,
    PythonPerformanceResponse,
)
from app.settings import LlmConfigurationError, validate_gemini_settings

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parents[2]
PROMPT_DIR = BASE_DIR / "prompts"


def _read_prompt(filename: str) -> str:
    path = PROMPT_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"성과 확인 프롬프트 파일을 찾을 수 없습니다: {filename}")
    return path.read_text(encoding="utf-8").strip()


def _build_prompt(request: PythonPerformanceRequest) -> str:
    sections = [
        ("[성과 확인 해석 지침]", _read_prompt("performance/instructions.txt")),
        (
            "[백엔드 계산 데이터]",
            json.dumps(request.model_dump(mode="json"), ensure_ascii=False, indent=2),
        ),
        ("[응답 형식]", _read_prompt("performance/response_format.txt")),
    ]
    return "\n\n".join(f"{title}\n{content}" for title, content in sections)


def analyze_performance_service(request: PythonPerformanceRequest):
    try:
        validate_gemini_settings("performance")
    except LlmConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    logger.info(
        "Performance request received: performanceTrackingId=%s metrics=%s",
        request.performanceTrackingId,
        len(request.metricResults),
    )

    try:
        prompt = _build_prompt(request)
        client = get_gemini_client("performance")
        response = client.models.generate_content(
            model=get_gemini_model(),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiPerformanceResponseSchema,
                temperature=0.1,
                max_output_tokens=8192,
            ),
        )

        raw_text = response.text or ""
        parsed = parse_llm_json(raw_text)
        validated = PythonPerformanceResponse.model_validate(parsed)

        valid_metric_keys = {
            str(item.get("metricKey") or item.get("metric_key"))
            for item in request.metricResults
            if item.get("metricKey") or item.get("metric_key")
        }
        invalid_keys = [
            item.metricKey
            for item in validated.metricInsights
            if item.metricKey not in valid_metric_keys
        ]
        if invalid_keys:
            raise ValueError(
                f"Gemini performance response contains unknown metric keys: {invalid_keys}"
            )

        logger.info(
            "Performance analysis completed: performanceTrackingId=%s",
            request.performanceTrackingId,
        )
        return validated.model_dump(mode="json")
    except HTTPException:
        raise
    except Exception as error:
        logger.exception(
            "Gemini performance analysis failed: performanceTrackingId=%s",
            request.performanceTrackingId,
        )
        raise HTTPException(
            status_code=502,
            detail=f"Gemini performance analysis failed: {type(error).__name__}: {error}",
        ) from error
