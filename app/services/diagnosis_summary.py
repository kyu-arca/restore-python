from app.schemas import PythonDiagnosisRequest


def safe_number(value):
    if value is None:
        return 0

    try:
        return float(value)
    except (TypeError, ValueError):
        return 0


def _as_dict(row):
    if hasattr(row, "model_dump"):
        return row.model_dump(mode="json")
    return row


def _first(row, *keys, default=None):
    row = _as_dict(row)
    for key in keys:
        if key in row and row.get(key) is not None:
            return row.get(key)
    return default


def _month_key(value):
    if value is None:
        return "UNKNOWN"

    text = str(value)
    return text[:7] if len(text) >= 7 else "UNKNOWN"


def get_sale_order_id(sale):
    return _first(
        sale,
        "saleOrderId",
        "sale_order_id",
        "orderId",
        "order_id",
        default=None,
    )


def get_sale_order_amount(sale):
    """
    SaleOrders 기준 최종 결제금액.
    orderPaidAmount가 있으면 0원이어도 그대로 사용한다.
    없을 때만 lineAmount/amount로 fallback한다.
    """
    order_amount = _first(
        sale,
        "orderPaidAmount",
        "order_paid_amount",
        "paidAmount",
        "paid_amount",
        default=None,
    )

    if order_amount is not None:
        return safe_number(order_amount)

    line_amount = _first(
        sale,
        "lineAmount",
        "line_amount",
        "amount",
        default=0,
    )

    return safe_number(line_amount)


def get_sale_line_amount(sale):
    """
    상품 라인 금액.
    Sale.amount 또는 lineAmount 기준.
    """
    line_amount = _first(
        sale,
        "lineAmount",
        "line_amount",
        "amount",
        default=0,
    )

    return safe_number(line_amount)


def get_sale_date(sale):
    return _first(
        sale,
        "orderPeriod",
        "order_period",
        "createdDate",
        "created_date",
        default=None,
    )


def sum_unique_order_paid_amount(sales):
    """
    SaleOrders 기준 최종 매출 합계.
    같은 주문에 Sale row가 여러 개 있어도 orderPaidAmount는 한 번만 더한다.
    """
    orders = {}

    for index, sale in enumerate(sales or []):
        order_id = get_sale_order_id(sale)

        if order_id is None:
            synthetic_id = f"sale-{_first(sale, 'saleId', 'sale_id', 'id', default=index)}"
            orders[synthetic_id] = get_sale_line_amount(sale)
            continue

        if order_id not in orders:
            orders[order_id] = get_sale_order_amount(sale)

    return sum(orders.values())


def summarize_sales_by_month(sales):
    """
    월별 매출도 SaleOrders 기준으로 중복 제거한다.
    """
    orders = {}

    for index, sale in enumerate(sales or []):
        order_id = get_sale_order_id(sale)
        raw_date = get_sale_date(sale)
        month = _month_key(raw_date)

        if order_id is None:
            synthetic_id = f"sale-{_first(sale, 'saleId', 'sale_id', 'id', default=index)}"
            orders[synthetic_id] = {
                "month": month,
                "amount": get_sale_line_amount(sale),
            }
            continue

        if order_id not in orders:
            orders[order_id] = {
                "month": month,
                "amount": get_sale_order_amount(sale),
            }

    result = {}

    for order in orders.values():
        month = order["month"]

        result.setdefault(month, {
            "count": 0,
            "amount": 0,
        })

        result[month]["count"] += 1
        result[month]["amount"] += safe_number(order["amount"])

    return result


def sum_amount(rows):
    return sum(safe_number(_as_dict(row).get("amount")) for row in rows)


def summarize_by_month(rows, date_field):
    result = {}

    for row in rows:
        row = _as_dict(row)
        raw_date = row.get(date_field)
        month_key = _month_key(raw_date)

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
    sales_monthly = summarize_sales_by_month(request.sales)
    expenses_monthly = summarize_by_month(request.expenses, "createdDate")
    losses_monthly = summarize_by_month(request.losses, "createdDate")

    sales_total = sum_unique_order_paid_amount(request.sales)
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
        "products": [item.model_dump(mode="json") for item in request.products],
    }