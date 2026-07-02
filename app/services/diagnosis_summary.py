from app.schemas import PythonDiagnosisRequest


def safe_number(value):
    if value is None:
        return 0

    try:
        return float(value)
    except (TypeError, ValueError):
        return 0


def sum_amount(rows):
    return sum(safe_number(row.get("amount")) for row in rows)


def summarize_by_month(rows, date_field):
    result = {}

    for row in rows:
        raw_date = row.get(date_field)
        month_key = str(raw_date)[:7] if raw_date else "UNKNOWN"

        result.setdefault(month_key, {
            "count": 0,
            "amount": 0,
        })

        result[month_key]["count"] += 1
        result[month_key]["amount"] += safe_number(row.get("amount"))

    return result


def detect_trend(monthly_summary):
    months = sorted(monthly_summary.keys())

    if len(months) < 2:
        return "UNKNOWN"

    first_amount = monthly_summary[months[0]].get("amount", 0)
    last_amount = monthly_summary[months[-1]].get("amount", 0)

    if first_amount == 0 and last_amount == 0:
        return "UNKNOWN"

    diff_rate = (last_amount - first_amount) / first_amount if first_amount else 0

    if diff_rate > 0.05:
        return "UP"
    if diff_rate < -0.05:
        return "DOWN"

    return "STABLE"


def summarize_request(request: PythonDiagnosisRequest):
    sales_monthly = summarize_by_month(request.sales, "orderPeriod")
    expenses_monthly = summarize_by_month(request.expenses, "createdDate")
    losses_monthly = summarize_by_month(request.losses, "createdDate")

    sales_total = sum_amount(request.sales)
    expense_total = sum_amount(request.expenses)
    loss_total = sum_amount(request.losses)

    return {
        "businessName": request.business.businessName,
        "periodType": request.diagnosisRequest.periodType,
        "startDate": str(request.diagnosisRequest.startDate),
        "endDate": str(request.diagnosisRequest.endDate),
        "purpose": request.diagnosisRequest.purpose,
        "concern": request.diagnosisRequest.concern,
        "salesTotal": sales_total,
        "expenseTotal": expense_total,
        "lossTotal": loss_total,
        "profitEstimate": sales_total - expense_total - loss_total,
        "salesCount": len(request.sales),
        "expenseCount": len(request.expenses),
        "lossCount": len(request.losses),
        "productCount": len(request.products),
        "salesMonthly": sales_monthly,
        "expensesMonthly": expenses_monthly,
        "lossesMonthly": losses_monthly,
        "salesTrend": detect_trend(sales_monthly),
        "expenseTrend": detect_trend(expenses_monthly),
        "lossTrend": detect_trend(losses_monthly),
        "products": request.products,
    }