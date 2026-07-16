import logging

from fastapi import HTTPException

from app.clients.gemini_client import call_gemini_v6
from app.mappers.diagnosis_input_mapper import build_java_like_input
from app.mappers.diagnosis_response_mapper import build_response_from_v6
from app.schemas import PythonDiagnosisRequest
from app.services.diagnosis_score import calculate_diagnosis_score
from app.services.diagnosis_summary import summarize_request
from app.settings import LlmConfigurationError, validate_gemini_settings

logger = logging.getLogger(__name__)


def analyze_diagnosis_service(request: PythonDiagnosisRequest):
    try:
        validate_gemini_settings("diagnosis")
    except LlmConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    summary = summarize_request(request)
    logger.info(
        "Diagnosis request received: diagnosisId=%s businessId=%s category=%s sales=%s expenses=%s losses=%s products=%s",
        request.diagnosisRequest.diagnosisId,
        request.business.businessId,
        request.business.businessCategory,
        len(request.sales),
        len(request.expenses),
        len(request.losses),
        len(request.products),
    )

    try:
        score_result = calculate_diagnosis_score(request, summary)
        java_like_input = build_java_like_input(request, summary, score_result)
        normalized, raw_text, prompt_bundle = call_gemini_v6(java_like_input)

        response = build_response_from_v6(
            request=request,
            summary=summary,
            normalized=normalized,
            raw_text=raw_text,
            prompt_bundle=prompt_bundle,
            score_result=score_result,
        )
        logger.info(
            "Diagnosis completed: diagnosisId=%s promptProfile=%s",
            request.diagnosisRequest.diagnosisId,
            prompt_bundle.get("business_category"),
        )
        return response
    except HTTPException:
        raise
    except Exception as error:
        logger.exception(
            "Gemini diagnosis failed: diagnosisId=%s",
            request.diagnosisRequest.diagnosisId,
        )
        raise HTTPException(
            status_code=502,
            detail=f"Gemini diagnosis failed: {type(error).__name__}: {error}",
        ) from error
