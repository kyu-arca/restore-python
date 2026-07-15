from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from typing import Any

from app.services.diagnosis_summary import safe_number

DAY_ORDER = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def _first(row: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in row and row.get(key) is not None:
            return row.get(key)
    return default


def _month_key(value: Any) -> str:
    if value is None:
        return "UNKNOWN"

    text = str(value)
    return text[:7] if len(text) >= 7 else "UNKNOWN"


def _weekday(value: Any) -> str:
    if value is None:
        return "UNKNOWN"

    if isinstance(value, datetime):
        return DAY_ORDER[value.weekday()]

    if isinstance(value, date):
        return DAY_ORDER[value.weekday()]

    text = str(value)[:10]

    try:
        parsed = datetime.fromisoformat(text)
        return DAY_ORDER[parsed.weekday()]
    except ValueError:
        return "UNKNOWN"


def _round_number(value: float, digits: int = 1) -> float:
    return round(float(value or 0), digits)


def _int_money(value: float) -> int:
    return int(round(float(value or 0)))


def _share(part: float, total: float) -> float:
    if not total:
        return 0.0

    return _round_number((part / total) * 100, 1)


def _sum_order_count(row: dict[str, Any]) -> float:
    count = safe_number(
        _first(
            row,
            "orderCount",
            "order_count",
            "quantity",
            default=0,
        )
    )

    return count if count > 0 else 1


def _sum_loss_quantity(row: dict[str, Any]) -> float:
    quantity = safe_number(
        _first(
            row,
            "quantity",
            "lossQuantity",
            "loss_quantity",
            default=0,
        )
    )

    return quantity if quantity > 0 else 1


def _is_named_loss_category(category_name: Any) -> bool:
    text = str(category_name or "").strip()
    return bool(text) and text not in {"미분류", "기타", "UNKNOWN", "None"}


def _loss_target_identity(loss: dict[str, Any]) -> tuple[str, Any, str, Any, str | None]:
    """
    손실 row가 상품에 직접 연결되지 않은 경우에도 우유/생크림처럼
    loss category 자체가 LLM의 COMPONENT 추적 대상이 될 수 있게 정규화한다.
    """
    product_id = _first(loss, "productId", "product_id")
    product_name = _first(loss, "productName", "product_name", default=None)
    category_id = _first(loss, "categoryId", "category_id")
    category_name = _first(loss, "categoryName", "category_name", default="미분류")

    if product_id is not None or product_name:
        return "PRODUCT", product_id, product_name or "미확인 상품", category_id, category_name

    if category_id is not None and _is_named_loss_category(category_name):
        return "COMPONENT", category_id, category_name, category_id, category_name

    return "CATEGORY", category_id, category_name or "미분류", category_id, category_name


def _build_component_aggregates_from_loss_targets(loss_aggregates: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    component_rows = []
    for row in loss_aggregates.get("by_target") or []:
        if row.get("target_type") != "COMPONENT":
            continue
        component_rows.append({
            "component_id": row.get("target_id"),
            "component_name": row.get("target_name"),
            "category_name": row.get("category_name") or row.get("target_name"),
            "loss_amount": row.get("amount", 0),
            "loss_quantity": row.get("quantity", 0),
            "loss_share": row.get("share", 0),
            "count": row.get("count", 0),
            "source": "loss_category",
            "usage_note": "상품 구성품 테이블이 없을 때 손실 카테고리를 구성품성 지표로 사용합니다.",
        })
    return _top_n(component_rows, "loss_amount", 10)


def _sort_monthly(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(rows, key=lambda item: item.get("month") or "")


def _top_n(rows: list[dict[str, Any]], key: str, n: int = 5) -> list[dict[str, Any]]:
    return sorted(
        rows,
        key=lambda item: safe_number(item.get(key)),
        reverse=True,
    )[:n]


def _sale_order_id(sale: dict[str, Any]) -> Any:
    return _first(
        sale,
        "saleOrderId",
        "sale_order_id",
        "orderId",
        "order_id",
        default=None,
    )


def _sale_order_amount(sale: dict[str, Any]) -> float:
    """
    주문 최종 결제금액.
    orderPaidAmount가 있으면 0원이어도 그대로 사용한다.
    없을 때만 lineAmount/amount로 fallback한다.

    주의:
    같은 주문에 Sale row가 여러 개 있을 수 있으므로,
    이 값은 unique saleOrderId 기준으로만 합산해야 한다.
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
        "salesAmount",
        "sales_amount",
        default=0,
    )

    return safe_number(line_amount)


def _sale_line_amount(sale: dict[str, Any]) -> float:
    """
    상품 라인 금액.
    product_aggregates 계산에 사용한다.
    """
    return safe_number(
        _first(
            sale,
            "lineAmount",
            "line_amount",
            "amount",
            "salesAmount",
            "sales_amount",
            default=0,
        )
    )


def _sale_date(sale: dict[str, Any]) -> Any:
    return _first(
        sale,
        "orderPeriod",
        "order_period",
        "createdDate",
        "created_date",
        default=None,
    )


def _sale_channel(sale: dict[str, Any]) -> str:
    return str(
        _first(
            sale,
            "salesChannel",
            "sales_channel",
            "sourceType",
            "source_type",
            default="UNKNOWN",
        )
        or "UNKNOWN"
    ).upper()


def _sale_payment_method(sale: dict[str, Any]) -> str:
    return str(
        _first(
            sale,
            "paymentMethod",
            "payment_method",
            "productPaidBy",
            "product_paid_by",
            default="UNKNOWN",
        )
        or "UNKNOWN"
    ).upper()


def _unique_sale_orders(sales: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    SaleOrders 기준 주문 목록 생성.

    새 매출 구조:
    - SaleOrders = 주문/결제 1건
    - Sale = 주문 안의 상품 라인 1개

    따라서 월별/요일별/채널별 전체 매출은 saleOrderId 기준으로 중복 제거해야 한다.
    """
    orders = {}

    for index, sale in enumerate(sales or []):
        order_id = _sale_order_id(sale)

        if order_id is None:
            order_id = f"sale-{_first(sale, 'saleId', 'sale_id', 'id', default=index)}"

        if order_id in orders:
            continue

        orders[order_id] = {
            "sale_order_id": order_id,
            "amount": _sale_order_amount(sale),
            "order_count": 1,
            "order_period": _sale_date(sale),
            "sales_channel": _sale_channel(sale),
            "payment_method": _sale_payment_method(sale),
        }

    return list(orders.values())


def _build_sales_aggregates(sales: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    monthly = defaultdict(lambda: {"sales_amount": 0.0, "order_count": 0.0})
    by_weekday = defaultdict(lambda: {"sales_amount": 0.0, "order_count": 0.0})
    by_channel = defaultdict(lambda: {"sales_amount": 0.0, "order_count": 0.0})
    by_payment_method = defaultdict(lambda: {"sales_amount": 0.0, "order_count": 0.0})

    total_sales = 0.0
    orders = _unique_sale_orders(sales)

    for order in orders:
        amount = safe_number(order.get("amount"))
        raw_date = order.get("order_period")
        month = _month_key(raw_date)
        day = _weekday(raw_date)
        channel = order.get("sales_channel") or "UNKNOWN"
        payment_method = order.get("payment_method") or "UNKNOWN"

        monthly[month]["sales_amount"] += amount
        monthly[month]["order_count"] += 1

        by_weekday[day]["sales_amount"] += amount
        by_weekday[day]["order_count"] += 1

        by_channel[channel]["sales_amount"] += amount
        by_channel[channel]["order_count"] += 1

        by_payment_method[payment_method]["sales_amount"] += amount
        by_payment_method[payment_method]["order_count"] += 1

        total_sales += amount

    monthly_rows = []
    for month, data in monthly.items():
        order_count = data["order_count"]

        monthly_rows.append({
            "month": month,
            "sales_amount": _int_money(data["sales_amount"]),
            "order_count": _int_money(order_count),
            "average_order_value": _int_money(data["sales_amount"] / order_count) if order_count else 0,
        })

    weekday_rows = []
    for day in DAY_ORDER + ["UNKNOWN"]:
        if day not in by_weekday:
            continue

        data = by_weekday[day]
        order_count = data["order_count"]

        weekday_rows.append({
            "day": day,
            "sales_amount": _int_money(data["sales_amount"]),
            "order_count": _int_money(order_count),
            "average_order_value": _int_money(data["sales_amount"] / order_count) if order_count else 0,
        })

    channel_rows = []
    for channel, data in sorted(by_channel.items()):
        order_count = data["order_count"]

        channel_rows.append({
            "sales_channel": channel,
            "sales_amount": _int_money(data["sales_amount"]),
            "order_count": _int_money(order_count),
            "average_order_value": _int_money(data["sales_amount"] / order_count) if order_count else 0,
            "sales_share": _share(data["sales_amount"], total_sales),
        })

    payment_rows = []
    for method, data in sorted(by_payment_method.items()):
        order_count = data["order_count"]

        payment_rows.append({
            "payment_method": method,
            "sales_amount": _int_money(data["sales_amount"]),
            "order_count": _int_money(order_count),
            "average_order_value": _int_money(data["sales_amount"] / order_count) if order_count else 0,
            "sales_share": _share(data["sales_amount"], total_sales),
        })

    return {
        "monthly": _sort_monthly(monthly_rows),
        "by_weekday": weekday_rows,
        "by_channel": channel_rows,
        "by_payment_method": payment_rows,
    }


def _build_expense_aggregates(expenses: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    monthly = defaultdict(lambda: {"expense_amount": 0.0, "count": 0})
    by_category = defaultdict(lambda: {
        "category_id": None,
        "category_name": "미분류",
        "type": None,
        "amount": 0.0,
        "count": 0,
    })
    total = 0.0

    for expense in expenses:
        amount = safe_number(
            _first(
                expense,
                "amount",
                "expenseAmount",
                "expense_amount",
                default=0,
            )
        )
        raw_date = _first(
            expense,
            "createdDate",
            "created_date",
            "expenseDate",
            "expense_date",
        )
        month = _month_key(raw_date)
        category_id = _first(expense, "categoryId", "category_id")
        category_name = _first(expense, "categoryName", "category_name", "type", default="미분류")
        key = (category_id, category_name)

        monthly[month]["expense_amount"] += amount
        monthly[month]["count"] += 1

        by_category[key]["category_id"] = category_id
        by_category[key]["category_name"] = category_name or "미분류"
        by_category[key]["type"] = _first(expense, "type", default=by_category[key]["type"])
        by_category[key]["amount"] += amount
        by_category[key]["count"] += 1

        total += amount

    monthly_rows = [
        {
            "month": month,
            "expense_amount": _int_money(data["expense_amount"]),
            "count": data["count"],
        }
        for month, data in monthly.items()
    ]

    category_rows = []
    for data in by_category.values():
        category_rows.append({
            "category_id": data["category_id"],
            "category_name": data["category_name"],
            "type": data["type"],
            "amount": _int_money(data["amount"]),
            "share": _share(data["amount"], total),
            "count": data["count"],
        })

    return {
        "monthly": _sort_monthly(monthly_rows),
        "by_category": _top_n(category_rows, "amount", 12),
    }


def _build_loss_aggregates(losses: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    monthly = defaultdict(lambda: {"loss_amount": 0.0, "loss_quantity": 0.0, "count": 0})
    by_category = defaultdict(lambda: {
        "category_id": None,
        "category_name": "미분류",
        "amount": 0.0,
        "quantity": 0.0,
        "count": 0,
    })
    by_target = defaultdict(lambda: {
        "target_type": "CATEGORY",
        "target_id": None,
        "target_name": "미분류",
        "product_id": None,
        "product_name": None,
        "category_id": None,
        "category_name": None,
        "amount": 0.0,
        "quantity": 0.0,
        "count": 0,
    })
    total = 0.0

    for loss in losses:
        amount = safe_number(
            _first(
                loss,
                "amount",
                "lossAmount",
                "loss_amount",
                default=0,
            )
        )
        quantity = _sum_loss_quantity(loss)
        raw_date = _first(loss, "createdDate", "created_date", "lossDate", "loss_date")
        month = _month_key(raw_date)
        category_id = _first(loss, "categoryId", "category_id")
        category_name = _first(loss, "categoryName", "category_name", default="미분류")
        target_type, target_id, target_name, target_category_id, target_category_name = _loss_target_identity(loss)
        product_id = _first(loss, "productId", "product_id")
        product_name = _first(loss, "productName", "product_name", default=None)

        monthly[month]["loss_amount"] += amount
        monthly[month]["loss_quantity"] += quantity
        monthly[month]["count"] += 1

        category_key = (category_id, category_name)
        by_category[category_key]["category_id"] = category_id
        by_category[category_key]["category_name"] = category_name or "미분류"
        by_category[category_key]["amount"] += amount
        by_category[category_key]["quantity"] += quantity
        by_category[category_key]["count"] += 1

        target_key = (target_type, target_id, target_name)
        by_target[target_key]["target_type"] = target_type
        by_target[target_key]["target_id"] = target_id
        by_target[target_key]["target_name"] = target_name or "미분류"
        by_target[target_key]["product_id"] = product_id
        by_target[target_key]["product_name"] = product_name
        by_target[target_key]["category_id"] = target_category_id
        by_target[target_key]["category_name"] = target_category_name
        by_target[target_key]["amount"] += amount
        by_target[target_key]["quantity"] += quantity
        by_target[target_key]["count"] += 1

        total += amount

    monthly_rows = [
        {
            "month": month,
            "loss_amount": _int_money(data["loss_amount"]),
            "loss_quantity": _round_number(data["loss_quantity"], 1),
            "count": data["count"],
        }
        for month, data in monthly.items()
    ]

    category_rows = []
    for data in by_category.values():
        category_rows.append({
            "category_id": data["category_id"],
            "category_name": data["category_name"],
            "amount": _int_money(data["amount"]),
            "quantity": _round_number(data["quantity"], 1),
            "share": _share(data["amount"], total),
            "count": data["count"],
        })

    target_rows = []
    for data in by_target.values():
        target_rows.append({
            "target_type": data["target_type"],
            "target_id": data["target_id"],
            "target_name": data["target_name"],
            "product_id": data["product_id"],
            "product_name": data["product_name"],
            "category_id": data["category_id"],
            "category_name": data["category_name"],
            "amount": _int_money(data["amount"]),
            "quantity": _round_number(data["quantity"], 1),
            "share": _share(data["amount"], total),
            "count": data["count"],
        })

    return {
        "monthly": _sort_monthly(monthly_rows),
        "by_category": _top_n(category_rows, "amount", 10),
        "by_target": _top_n(target_rows, "amount", 10),
    }


def _build_product_aggregates(
    products: list[dict[str, Any]],
    sales: list[dict[str, Any]],
    losses: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    sales_by_product = defaultdict(lambda: {"sales_amount": 0.0, "order_count": 0.0})
    loss_by_product = defaultdict(lambda: {"loss_amount": 0.0, "loss_quantity": 0.0})

    total_sales = 0.0
    total_orders = 0.0

    for sale in sales:
        product_id = _first(sale, "productId", "product_id")
        product_name = _first(sale, "productName", "product_name", default="미확인 상품")
        key = (product_id, product_name)

        amount = _sale_line_amount(sale)
        order_count = _sum_order_count(sale)

        sales_by_product[key]["sales_amount"] += amount
        sales_by_product[key]["order_count"] += order_count

        total_sales += amount
        total_orders += order_count

    for loss in losses:
        product_id = _first(loss, "productId", "product_id")
        product_name = _first(loss, "productName", "product_name", default="미확인 상품")
        key = (product_id, product_name)

        loss_by_product[key]["loss_amount"] += safe_number(
            _first(
                loss,
                "amount",
                "lossAmount",
                "loss_amount",
                default=0,
            )
        )
        loss_by_product[key]["loss_quantity"] += _sum_loss_quantity(loss)

    product_rows = []
    seen_keys = set()

    for product in products:
        product_id = _first(product, "productId", "product_id")
        product_name = _first(product, "productName", "product_name", default="미확인 상품")
        key = (product_id, product_name)
        seen_keys.add(key)

        price = safe_number(_first(product, "price", default=0))
        cost = safe_number(_first(product, "cost", default=0))
        margin_amount = safe_number(
            _first(
                product,
                "marginAmount",
                "margin_amount",
                default=price - cost,
            )
        )
        margin_rate = safe_number(
            _first(
                product,
                "marginRate",
                "margin_rate",
                default=(margin_amount / price * 100 if price else 0),
            )
        )

        sales_data = sales_by_product.get(key, {"sales_amount": 0.0, "order_count": 0.0})
        loss_data = loss_by_product.get(key, {"loss_amount": 0.0, "loss_quantity": 0.0})

        product_rows.append({
            "product_id": product_id,
            "product_name": product_name,
            "category_name": _first(product, "categoryName", "category_name"),
            "sale_status": _first(product, "saleStatus", "sale_status"),
            "price": _int_money(price),
            "cost": _int_money(cost),
            "margin_amount": _int_money(margin_amount),
            "margin_rate": _round_number(margin_rate, 1),
            "sales_amount": _int_money(sales_data["sales_amount"]),
            "order_count": _int_money(sales_data["order_count"]),
            "sales_share": _share(sales_data["sales_amount"], total_sales),
            "order_share": _share(sales_data["order_count"], total_orders),
            "loss_amount": _int_money(loss_data["loss_amount"]),
            "loss_quantity": _round_number(loss_data["loss_quantity"], 1),
        })

    for key, sales_data in sales_by_product.items():
        if key in seen_keys:
            continue

        product_id, product_name = key
        loss_data = loss_by_product.get(key, {"loss_amount": 0.0, "loss_quantity": 0.0})

        product_rows.append({
            "product_id": product_id,
            "product_name": product_name,
            "category_name": None,
            "sale_status": None,
            "price": 0,
            "cost": 0,
            "margin_amount": 0,
            "margin_rate": 0,
            "sales_amount": _int_money(sales_data["sales_amount"]),
            "order_count": _int_money(sales_data["order_count"]),
            "sales_share": _share(sales_data["sales_amount"], total_sales),
            "order_share": _share(sales_data["order_count"], total_orders),
            "loss_amount": _int_money(loss_data["loss_amount"]),
            "loss_quantity": _round_number(loss_data["loss_quantity"], 1),
        })

    return sorted(
        product_rows,
        key=lambda item: (
            safe_number(item.get("sales_amount")),
            safe_number(item.get("loss_amount")),
        ),
        reverse=True,
    )[:30]


def _build_product_patterns(product_aggregates: list[dict[str, Any]]) -> dict[str, Any]:
    total_category_sales = defaultdict(lambda: {
        "sales_amount": 0.0,
        "order_count": 0.0,
        "product_count": 0,
    })

    for product in product_aggregates:
        category = product.get("category_name") or "미분류"
        total_category_sales[category]["sales_amount"] += safe_number(product.get("sales_amount"))
        total_category_sales[category]["order_count"] += safe_number(product.get("order_count"))
        total_category_sales[category]["product_count"] += 1

    category_sales = [
        {
            "category_name": category,
            "sales_amount": _int_money(data["sales_amount"]),
            "order_count": _int_money(data["order_count"]),
            "product_count": data["product_count"],
        }
        for category, data in total_category_sales.items()
    ]

    low_margin = sorted(
        [
            product
            for product in product_aggregates
            if safe_number(product.get("sales_amount")) > 0
        ],
        key=lambda item: safe_number(item.get("margin_rate")),
    )[:5]

    high_margin_candidates = sorted(
        [
            product
            for product in product_aggregates
            if safe_number(product.get("margin_rate")) >= 45
            and safe_number(product.get("sales_amount")) > 0
        ],
        key=lambda item: (
            safe_number(item.get("margin_rate")),
            safe_number(item.get("sales_amount")),
        ),
        reverse=True,
    )[:5]

    loss_related = [
        product
        for product in _top_n(product_aggregates, "loss_amount", 5)
        if safe_number(product.get("loss_amount")) > 0
    ]

    return {
        "top_products": _top_n(product_aggregates, "sales_amount", 5),
        "low_margin_products": low_margin,
        "high_margin_addon_candidates": high_margin_candidates,
        "loss_related_products": loss_related,
        "category_sales": _top_n(category_sales, "sales_amount", 8),
        "usage_note": "상품명, 카테고리명, 채널명은 입력 데이터에 존재하는 값만 사용한다.",
    }


def compact_diagnosis_input(
    sales: list[dict[str, Any]],
    expenses: list[dict[str, Any]],
    losses: list[dict[str, Any]],
    products: list[dict[str, Any]],
) -> dict[str, Any]:
    sales_aggregates = _build_sales_aggregates(sales)
    expense_aggregates = _build_expense_aggregates(expenses)
    loss_aggregates = _build_loss_aggregates(losses)
    product_aggregates = _build_product_aggregates(products, sales, losses)
    component_aggregates = _build_component_aggregates_from_loss_targets(loss_aggregates)
    product_patterns = _build_product_patterns(product_aggregates)

    return {
        "sales_aggregates": sales_aggregates,
        "expense_aggregates": expense_aggregates,
        "loss_aggregates": loss_aggregates,
        "product_aggregates": product_aggregates,
        "component_aggregates": component_aggregates,
        "product_patterns": product_patterns,
        "market_context": {
            "has_market_analysis": False,
            "summary": "현재 진단 입력에는 외부 상권 분석 데이터가 포함되지 않았습니다.",
        },
        "data_quality": {
            "sales_row_count": len(sales),
            "sales_order_count": len(_unique_sale_orders(sales)),
            "sales_line_count": len(sales),
            "expense_row_count": len(expenses),
            "loss_row_count": len(losses),
            "product_count": len(products),
            "component_count": len(component_aggregates),
            "linked_product_component_count": 0,
            "has_product_cost": any(
                safe_number(_first(product, "cost", default=0)) > 0
                for product in products
            ),
            "has_component_data": bool(component_aggregates),
            "has_market_data": False,
            "raw_ledger_row_count": len(sales) + len(expenses) + len(losses),
            "raw_row_count_note": "원본 장부 row는 Python에서 월별/요일별/채널별/상품별 요약으로 압축해 LLM에 전달했습니다.",
            "limitations": [
                "현재 입력에는 시간대별 매출, 고객 리뷰, 날씨, 경쟁사 데이터가 포함되어 있지 않습니다.",
                "상품 구성품 직접 연결 데이터는 없지만, 상품과 연결되지 않은 손실 카테고리는 구성품성 손실 지표로 정리했습니다.",
                "상권 분석 데이터는 이번 진단 입력에 포함되지 않았습니다.",
            ],
        },
    }