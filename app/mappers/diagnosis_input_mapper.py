from typing import Any

from app.prompt_context import resolve_prompt_context_from_business
from app.schemas import PythonDiagnosisRequest
from app.services.diagnosis_compactor import compact_diagnosis_input


def build_java_like_input(
    request: PythonDiagnosisRequest,
    summary: dict[str, Any],
    score_result: dict[str, Any],
) -> dict[str, Any]:
    diagnosis_request = request.diagnosisRequest

    prompt_context = resolve_prompt_context_from_business(
        business_category=request.business.businessCategory,
        business_type=request.business.businessType,
    )

    compacted = compact_diagnosis_input(
        sales=[item.model_dump(mode="json") for item in request.sales],
        expenses=[item.model_dump(mode="json") for item in request.expenses],
        losses=[item.model_dump(mode="json") for item in request.losses],
        products=[item.model_dump(mode="json") for item in request.products],
    )

    return {
        "request_context": {
            "diagnosis_id": diagnosis_request.diagnosisId,
            "purpose": diagnosis_request.purpose,
            "concern": diagnosis_request.concern,
            "period_type": diagnosis_request.periodType,
        },
        "business_context": {
            "business_id": request.business.businessId,
            "business_name": request.business.businessName,
            "business_type": prompt_context["business_type"],
            "business_category": prompt_context["business_category"],
            "backend_business_category": prompt_context["backend_business_category"],
            "industry_group": prompt_context["industry_group"],
            "operation_type": prompt_context.get("operation_type"),
            "raw_business_type": request.business.businessType,
            "raw_business_category": request.business.businessCategory,
            "address": request.business.address,
            "legal_dong_code": request.business.legalDongCode,
            "admin_dong_code": request.business.adminDongCode,
            "operating_days": ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
            "closed_days": [],
        },
        "analysis_period": {
            "start_date": str(diagnosis_request.startDate),
            "end_date": str(diagnosis_request.endDate),
            "period_type": diagnosis_request.periodType,
        },
        "score_context": {
            "score_version": score_result["version"],
            "final_score": score_result["score"],
            "overall_status": score_result["overallStatus"],
            "score_note": score_result["scoreNote"],
            "score_breakdown": score_result["breakdown"],
            "normalized_monthly": score_result["normalizedMonthly"],
            "instruction": "최종 점수와 상태는 Python 계산 결과입니다. LLM은 이를 재계산하거나 변경하지 말고 진단 설명과 실행계획의 근거로 사용합니다.",
        },
        "financial_summary": {
            # 기존 Python/Spring 변환 코드 호환용 필드
            "sales_total": summary["salesTotal"],
            "expense_total": summary["expenseTotal"],
            "loss_total": summary["lossTotal"],
            "profit_estimate": summary["profitEstimate"],
            "sales_count": summary["salesCount"],
            "expense_count": summary["expenseCount"],
            "loss_count": summary["lossCount"],
            "product_count": summary["productCount"],
            "sales_trend": summary["salesTrend"],
            "expense_trend": summary["expenseTrend"],
            "loss_trend": summary["lossTrend"],

            # llmTest v6 입력 구조와 가까운 필드
            "total_sales_amount": summary["salesTotal"],
            "total_expense_amount": summary["expenseTotal"],
            "total_loss_amount": summary["lossTotal"],
            "estimated_profit_amount": summary["profitEstimate"],
        },
        "monthly_summary": {
            "sales": summary["salesMonthly"],
            "expenses": summary["expensesMonthly"],
            "losses": summary["lossesMonthly"],
        },
        "sales_aggregates": compacted["sales_aggregates"],
        "product_aggregates": compacted["product_aggregates"],
        "component_aggregates": compacted["component_aggregates"],
        "expense_aggregates": compacted["expense_aggregates"],
        "loss_aggregates": compacted["loss_aggregates"],
        "product_patterns": compacted["product_patterns"],
        "market_context": compacted["market_context"],
        "data_quality": compacted["data_quality"],
    }
