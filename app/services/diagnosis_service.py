import logging
import os

from fastapi import HTTPException

from app.clients.gemini_client import call_gemini_v6
from app.mappers.diagnosis_input_mapper import build_java_like_input
from app.mappers.diagnosis_response_mapper import build_response_from_v6
from app.schemas import PythonDiagnosisRequest
from app.services.diagnosis_summary import summarize_request

logger = logging.getLogger(__name__)


def analyze_diagnosis_service(request: PythonDiagnosisRequest):
    llm_mode = os.getenv("DIAGNOSIS_LLM_MODE", "gemini").strip().lower()
    if llm_mode != "gemini":
        raise HTTPException(
            status_code=503,
            detail="AI 진단 서비스를 사용할 수 없습니다. Python 서버 설정을 확인해 주세요.",
        )

    try:
        summary = summarize_request(request)
        java_like_input = build_java_like_input(request, summary)
        normalized, raw_text, prompt_bundle = call_gemini_v6(java_like_input)

        return build_response_from_v6(
            request=request,
            summary=summary,
            normalized=normalized,
            raw_text=raw_text,
            prompt_bundle=prompt_bundle,
        )
    except HTTPException:
        raise
    except Exception as error:
        logger.exception(
            "Diagnosis analysis failed. diagnosis_id=%s category=%s",
            request.diagnosisRequest.diagnosisId,
            request.business.businessCategory,
        )
        raise HTTPException(
            status_code=500,
            detail="AI 진단 생성에 실패했습니다.",
        ) from error
