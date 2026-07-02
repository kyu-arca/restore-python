from typing import Any

from app.prompt_context import resolve_prompt_context_from_business
from app.schemas import PythonDiagnosisRequest
from app.services.diagnosis_summary import safe_number


def build_java_like_input(request: PythonDiagnosisRequest, summary: dict[str, Any]) -> dict[str, Any]:
    diagnosis_request = request.diagnosisRequest

    prompt_context = resolve_prompt_context_from_business(
        business_category=request.business.businessCategory,
        business_type=request.business.businessType,
    )

    product_aggregates = [
        {
            "product_id": product.get("productId"),
            "product_name": product.get("productName"),
            "category_name": product.get("categoryName"),
            "price": safe_number(product.get("price")),
            "cost": safe_number(product.get("cost")),
            "margin_amount": safe_number(product.get("marginAmount")),
            "margin_rate": safe_number(product.get("marginRate")),
            "sale_status": product.get("saleStatus"),
        }
        for product in request.products
    ]

    expense_aggregates = [
        {
            "expense_id": expense.get("expenseId"),
            "category_id": expense.get("categoryId"),
            "category_name": expense.get("categoryName"),
            "type": expense.get("type"),
            "amount": safe_number(expense.get("amount")),
            "created_date": expense.get("createdDate"),
            "memo": expense.get("memo"),
        }
        for expense in request.expenses
    ]

    loss_aggregates = [
        {
            "loss_id": loss.get("lossId"),
            "category_id": loss.get("categoryId"),
            "category_name": loss.get("categoryName"),
            "product_id": loss.get("productId"),
            "product_name": loss.get("productName"),
            "quantity": safe_number(loss.get("quantity")),
            "amount": safe_number(loss.get("amount")),
            "created_date": loss.get("createdDate"),
            "memo": loss.get("memo"),
        }
        for loss in request.losses
    ]

    sales_aggregates = [
        {
            "sale_id": sale.get("saleId"),
            "product_id": sale.get("productId"),
            "product_name": sale.get("productName"),
            "sales_channel": sale.get("salesChannel"),
            "paid_by": sale.get("productPaidBy"),
            "order_count": safe_number(sale.get("orderCount")),
            "amount": safe_number(sale.get("amount")),
            "order_period": sale.get("orderPeriod"),
            "memo": sale.get("memo"),
        }
        for sale in request.sales
    ]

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
        "financial_summary": {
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
        },
        "monthly_summary": {
            "sales": summary["salesMonthly"],
            "expenses": summary["expensesMonthly"],
            "losses": summary["lossesMonthly"],
        },
        "sales_aggregates": sales_aggregates,
        "product_aggregates": product_aggregates,
        "expense_aggregates": expense_aggregates,
        "loss_aggregates": loss_aggregates,
        "component_aggregates": [],
        "data_quality": {
            "has_sales": len(request.sales) > 0,
            "has_expenses": len(request.expenses) > 0,
            "has_losses": len(request.losses) > 0,
            "has_products": len(request.products) > 0,
            "limitations": [
                "현재 테스트 데이터에는 시간대별 매출, 고객 리뷰, 상권 변화, 날씨, 경쟁사 데이터가 포함되어 있지 않습니다.",
                "상품과 원재료 구성품의 직접 연결 데이터는 제공되지 않았습니다.",
            ],
        },
    }