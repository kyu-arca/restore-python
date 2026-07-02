import os

from fastapi import HTTPException

from app.clients.gemini_client import call_gemini_v6
from app.mappers.diagnosis_input_mapper import build_java_like_input
from app.mappers.diagnosis_response_mapper import build_response_from_v6
from app.schemas import PythonDiagnosisRequest
from app.services.diagnosis_summary import summarize_request


def analyze_diagnosis_service(request: PythonDiagnosisRequest):
    summary = summarize_request(request)

    print("===== Spring request summary =====")
    print({
        "diagnosisId": request.diagnosisRequest.diagnosisId,
        "businessName": request.business.businessName,
        "businessCategory": request.business.businessCategory,
        "businessType": request.business.businessType,
        "salesCount": len(request.sales),
        "expenseCount": len(request.expenses),
        "lossCount": len(request.losses),
        "productCount": len(request.products),
        "salesTotal": summary["salesTotal"],
        "expenseTotal": summary["expenseTotal"],
        "lossTotal": summary["lossTotal"],
        "salesTrend": summary["salesTrend"],
        "expenseTrend": summary["expenseTrend"],
        "lossTrend": summary["lossTrend"],
    })
    print("==================================")

    llm_mode = os.getenv("DIAGNOSIS_LLM_MODE", "mock").lower()

    if llm_mode != "gemini":
        raise HTTPException(
            status_code=500,
            detail="DIAGNOSIS_LLM_MODE must be gemini for real diagnosis test.",
        )

    try:
        print("===== Gemini v6 diagnosis start =====")

        java_like_input = build_java_like_input(request, summary)
        normalized, raw_text, prompt_bundle = call_gemini_v6(java_like_input)

        print("===== Gemini v6 diagnosis success =====")

        return build_response_from_v6(
            request=request,
            summary=summary,
            normalized=normalized,
            raw_text=raw_text,
            prompt_bundle=prompt_bundle,
        )

    except Exception as error:
        print("===== Gemini v6 diagnosis failed =====")
        print(type(error))
        print(repr(error))
        print("======================================")

        if os.getenv("DIAGNOSIS_FALLBACK_ON_ERROR", "false").lower() == "true":
            raise HTTPException(
                status_code=500,
                detail="Fallback mock is disabled after refactor. Use real Gemini response.",
            )

        raise HTTPException(
            status_code=500,
            detail=f"Gemini diagnosis failed: {type(error).__name__}: {error}",
        )