from __future__ import annotations

import calendar
from datetime import date
from typing import Any

from app.schemas import PythonDiagnosisRequest
from app.services.diagnosis_summary import safe_number

SCORE_VERSION = "financial-score-v1"


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _round(value: float, digits: int = 1) -> float:
    return round(float(value or 0), digits)


def _percentage(part: float, total: float) -> float | None:
    if total <= 0:
        return None
    return (part / total) * 100


def _month_key(value: date) -> str:
    return value.strftime("%Y-%m")


def _next_month(value: date) -> date:
    if value.month == 12:
        return date(value.year + 1, 1, 1)
    return date(value.year, value.month + 1, 1)


def _month_scopes(start_date: date, end_date: date) -> list[dict[str, Any]]:
    """분석 기간에 포함된 각 월과 실제 포함 일수를 반환한다."""
    if end_date < start_date:
        return []

    scopes: list[dict[str, Any]] = []
    cursor = date(start_date.year, start_date.month, 1)

    while cursor <= end_date:
        month_last = date(
            cursor.year,
            cursor.month,
            calendar.monthrange(cursor.year, cursor.month)[1],
        )
        scope_start = max(start_date, cursor)
        scope_end = min(end_date, month_last)

        if scope_start <= scope_end:
            scopes.append({
                "month": _month_key(cursor),
                "days": (scope_end - scope_start).days + 1,
            })

        cursor = _next_month(cursor)

    return scopes


def _daily_averages(
    monthly_summary: dict[str, Any],
    start_date: date,
    end_date: date,
) -> list[dict[str, Any]]:
    """
    월 합계를 분석 기간에 실제 포함된 일수로 나눠 일평균을 만든다.
    진행 중인 달과 완료된 달을 단순 월 합계로 비교하지 않기 위한 보정이다.
    """
    rows: list[dict[str, Any]] = []

    for scope in _month_scopes(start_date, end_date):
        month = scope["month"]
        days = max(int(scope["days"]), 1)
        amount = safe_number((monthly_summary.get(month) or {}).get("amount"))
        rows.append({
            "month": month,
            "amount": amount,
            "days": days,
            "dailyAverage": amount / days,
        })

    return rows


def _trend_rate(rows: list[dict[str, Any]]) -> float | None:
    """
    첫 구간과 최근 구간의 일평균을 비교한다.
    3개월 이상이면 양 끝 2개월 평균을 사용해 한 달의 일시적 변동을 완화한다.
    """
    if len(rows) < 2:
        return None

    window = 2 if len(rows) >= 3 else 1
    first_values = [safe_number(row.get("dailyAverage")) for row in rows[:window]]
    last_values = [safe_number(row.get("dailyAverage")) for row in rows[-window:]]

    first_average = sum(first_values) / len(first_values)
    last_average = sum(last_values) / len(last_values)

    if first_average <= 0:
        if last_average <= 0:
            return None
        return 1.0

    return (last_average - first_average) / first_average


def _status_from_score(score: int) -> str:
    if score >= 75:
        return "GOOD"
    if score >= 50:
        return "NEEDS_ATTENTION"
    return "CRITICAL"


def _score_profitability(summary: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    sales_total = safe_number(summary.get("salesTotal"))
    expense_total = safe_number(summary.get("expenseTotal"))
    loss_total = safe_number(summary.get("lossTotal"))
    expense_count = int(summary.get("expenseCount") or 0)

    if sales_total <= 0:
        return 0.0, {
            "metric": "profitMarginRate",
            "value": None,
            "unit": "%",
            "reason": "매출 데이터가 없어 수익성을 계산할 수 없습니다.",
        }

    if expense_count <= 0:
        return 15.0, {
            "metric": "profitMarginRate",
            "value": None,
            "unit": "%",
            "reason": "비용 데이터가 없어 수익성은 중립 점수로 반영했습니다.",
        }

    profit = sales_total - expense_total - loss_total
    margin_rate = (profit / sales_total) * 100

    # -10% 이하 0점, 30% 이상 30점으로 두고 구간 안에서는 연속 계산한다.
    score = ((margin_rate + 10) / 40) * 30
    score = _clamp(score, 0, 30)

    return score, {
        "metric": "profitMarginRate",
        "value": _round(margin_rate),
        "unit": "%",
        "reason": f"추정 이익률 {_round(margin_rate)}%를 반영했습니다.",
    }


def _score_sales_momentum(
    summary: dict[str, Any],
    start_date: date,
    end_date: date,
) -> tuple[float, dict[str, Any], float | None, list[dict[str, Any]]]:
    sales_total = safe_number(summary.get("salesTotal"))
    daily_rows = _daily_averages(
        summary.get("salesMonthly") or {},
        start_date,
        end_date,
    )
    trend_rate = _trend_rate(daily_rows)

    if sales_total <= 0:
        return 0.0, {
            "metric": "salesDailyAverageTrendRate",
            "value": None,
            "unit": "%",
            "reason": "매출 데이터가 없어 매출 흐름을 계산할 수 없습니다.",
        }, trend_rate, daily_rows

    if trend_rate is None:
        return 15.0, {
            "metric": "salesDailyAverageTrendRate",
            "value": None,
            "unit": "%",
            "reason": "비교 가능한 월이 1개뿐이라 매출 흐름은 중립 점수로 반영했습니다.",
        }, trend_rate, daily_rows

    trend_percent = trend_rate * 100
    # -30%면 0점, 0%면 15점, +20%면 25점이 되도록 연속 계산한다.
    score = _clamp(15 + (trend_percent * 0.5), 0, 25)

    return score, {
        "metric": "salesDailyAverageTrendRate",
        "value": _round(trend_percent),
        "unit": "%",
        "reason": f"월별 일평균 매출 변화율 {_round(trend_percent)}%를 반영했습니다.",
    }, trend_rate, daily_rows


def _score_loss_control(
    summary: dict[str, Any],
    start_date: date,
    end_date: date,
    sales_trend_rate: float | None,
) -> tuple[float, dict[str, Any], list[dict[str, Any]]]:
    sales_total = safe_number(summary.get("salesTotal"))
    loss_total = safe_number(summary.get("lossTotal"))
    loss_count = int(summary.get("lossCount") or 0)
    daily_rows = _daily_averages(
        summary.get("lossesMonthly") or {},
        start_date,
        end_date,
    )
    loss_trend_rate = _trend_rate(daily_rows)

    if sales_total <= 0:
        return 0.0, {
            "metric": "lossRate",
            "value": None,
            "unit": "%",
            "reason": "매출 데이터가 없어 손실률을 계산할 수 없습니다.",
        }, daily_rows

    if loss_count <= 0:
        # 손실 0원으로 단정하지 않고 미기록 가능성을 고려해 중립에 가깝게 반영한다.
        return 12.0, {
            "metric": "lossRate",
            "value": None,
            "unit": "%",
            "reason": "손실 기록이 없어 손실 없음으로 단정하지 않고 중립 점수로 반영했습니다.",
        }, daily_rows

    loss_rate = (loss_total / sales_total) * 100
    rate_score = _clamp(14 * (1 - (loss_rate / 8)), 0, 14)

    if loss_trend_rate is None:
        trend_score = 4.0
        pressure_percent = None
    else:
        pressure = loss_trend_rate - (sales_trend_rate or 0)
        pressure_percent = pressure * 100
        # 손실 증가율이 매출 증가율보다 40%p 높으면 0점,
        # 20%p 낮으면 6점이 되도록 계산한다.
        trend_score = _clamp(4 - (pressure_percent / 10), 0, 6)

    score = rate_score + trend_score
    reason = f"매출 대비 손실률 {_round(loss_rate)}%를 반영했습니다."
    if pressure_percent is not None:
        reason += f" 매출 대비 손실 증가 압력은 {_round(pressure_percent)}%p입니다."

    return score, {
        "metric": "lossRate",
        "value": _round(loss_rate),
        "unit": "%",
        "trendPressure": _round(pressure_percent) if pressure_percent is not None else None,
        "trendPressureUnit": "%p",
        "reason": reason,
    }, daily_rows


def _score_expense_control(
    summary: dict[str, Any],
    start_date: date,
    end_date: date,
    sales_trend_rate: float | None,
) -> tuple[float, dict[str, Any], list[dict[str, Any]]]:
    sales_total = safe_number(summary.get("salesTotal"))
    expense_total = safe_number(summary.get("expenseTotal"))
    expense_count = int(summary.get("expenseCount") or 0)
    daily_rows = _daily_averages(
        summary.get("expensesMonthly") or {},
        start_date,
        end_date,
    )
    expense_trend_rate = _trend_rate(daily_rows)

    if sales_total <= 0:
        return 0.0, {
            "metric": "expenseRate",
            "value": None,
            "unit": "%",
            "reason": "매출 데이터가 없어 비용률을 계산할 수 없습니다.",
        }, daily_rows

    if expense_count <= 0:
        return 4.0, {
            "metric": "expenseRate",
            "value": None,
            "unit": "%",
            "reason": "비용 데이터가 없어 비용 관리는 낮은 신뢰도로 반영했습니다.",
        }, daily_rows

    expense_rate = (expense_total / sales_total) * 100

    if expense_rate <= 55:
        ratio_score = 10.0
    elif expense_rate >= 100:
        ratio_score = 0.0
    else:
        ratio_score = 10 * (100 - expense_rate) / 45

    if expense_trend_rate is None:
        trend_score = 3.0
        pressure_percent = None
    else:
        pressure = expense_trend_rate - (sales_trend_rate or 0)
        pressure_percent = pressure * 100
        # 비용 증가율이 매출보다 30%p 높으면 0점,
        # 20%p 낮으면 5점이 되도록 계산한다.
        trend_score = _clamp(3 - (pressure_percent / 10), 0, 5)

    score = ratio_score + trend_score
    reason = f"매출 대비 비용률 {_round(expense_rate)}%를 반영했습니다."
    if pressure_percent is not None:
        reason += f" 매출 대비 비용 증가 압력은 {_round(pressure_percent)}%p입니다."

    return score, {
        "metric": "expenseRate",
        "value": _round(expense_rate),
        "unit": "%",
        "trendPressure": _round(pressure_percent) if pressure_percent is not None else None,
        "trendPressureUnit": "%p",
        "reason": reason,
    }, daily_rows


def _score_data_reliability(
    request: PythonDiagnosisRequest,
    summary: dict[str, Any],
    start_date: date,
    end_date: date,
) -> tuple[float, dict[str, Any]]:
    scopes = _month_scopes(start_date, end_date)
    expected_months = max(len(scopes), 1)
    sales_months = {
        month
        for month, row in (summary.get("salesMonthly") or {}).items()
        if safe_number((row or {}).get("amount")) > 0
    }

    score = 0.0
    components: dict[str, float] = {}

    components["salesPresence"] = 2.0 if safe_number(summary.get("salesTotal")) > 0 else 0.0
    components["salesPeriodCoverage"] = 2.0 * min(len(sales_months) / expected_months, 1)
    components["expenseTracking"] = 2.0 if int(summary.get("expenseCount") or 0) > 0 else 0.0
    components["lossTracking"] = 1.0 if int(summary.get("lossCount") or 0) > 0 else 0.0
    components["productCatalog"] = 1.0 if len(request.products) > 0 else 0.0
    components["productCost"] = 1.0 if any(safe_number(item.cost) > 0 for item in request.products) else 0.0

    dated_rows = 0
    total_rows = len(request.sales) + len(request.expenses) + len(request.losses)
    dated_rows += sum(1 for item in request.sales if item.orderPeriod is not None)
    dated_rows += sum(1 for item in request.expenses if item.createdDate is not None)
    dated_rows += sum(1 for item in request.losses if item.createdDate is not None)
    components["dateCompleteness"] = (
        min(dated_rows / total_rows, 1.0) if total_rows > 0 else 0.0
    )

    score = sum(components.values())
    score = _clamp(score, 0, 10)

    return score, {
        "metric": "dataReliability",
        "value": _round(score),
        "unit": "점",
        "components": {key: _round(value) for key, value in components.items()},
        "reason": f"장부 기간 커버리지와 매출·비용·손실·상품 데이터 충실도를 합산해 {_round(score)}/10점으로 계산했습니다.",
    }


def calculate_diagnosis_score(
    request: PythonDiagnosisRequest,
    summary: dict[str, Any],
) -> dict[str, Any]:
    """
    LLM 상태값이 아니라 실제 장부 요약으로 최종 진단 점수를 계산한다.

    구성:
    - profitability: 30
    - salesMomentum: 25
    - lossControl: 20
    - expenseControl: 15
    - dataReliability: 10
    """
    start_date = request.diagnosisRequest.startDate
    end_date = request.diagnosisRequest.endDate

    profitability_score, profitability_detail = _score_profitability(summary)
    (
        sales_score,
        sales_detail,
        sales_trend_rate,
        sales_daily_rows,
    ) = _score_sales_momentum(summary, start_date, end_date)
    loss_score, loss_detail, loss_daily_rows = _score_loss_control(
        summary,
        start_date,
        end_date,
        sales_trend_rate,
    )
    expense_score, expense_detail, expense_daily_rows = _score_expense_control(
        summary,
        start_date,
        end_date,
        sales_trend_rate,
    )
    reliability_score, reliability_detail = _score_data_reliability(
        request,
        summary,
        start_date,
        end_date,
    )

    breakdown = {
        "profitability": {
            "score": _round(profitability_score),
            "maxScore": 30,
            **profitability_detail,
        },
        "salesMomentum": {
            "score": _round(sales_score),
            "maxScore": 25,
            **sales_detail,
        },
        "lossControl": {
            "score": _round(loss_score),
            "maxScore": 20,
            **loss_detail,
        },
        "expenseControl": {
            "score": _round(expense_score),
            "maxScore": 15,
            **expense_detail,
        },
        "dataReliability": {
            "score": _round(reliability_score),
            "maxScore": 10,
            **reliability_detail,
        },
    }

    raw_score = sum(safe_number(item.get("score")) for item in breakdown.values())
    score = int(round(_clamp(raw_score, 0, 100)))
    overall_status = _status_from_score(score)

    score_note = (
        f"수익성 {breakdown['profitability']['score']}/30, "
        f"매출 흐름 {breakdown['salesMomentum']['score']}/25, "
        f"손실 관리 {breakdown['lossControl']['score']}/20, "
        f"비용 관리 {breakdown['expenseControl']['score']}/15, "
        f"데이터 신뢰도 {breakdown['dataReliability']['score']}/10"
    )

    return {
        "version": SCORE_VERSION,
        "score": score,
        "rawScore": _round(raw_score, 2),
        "overallStatus": overall_status,
        "scoreNote": score_note,
        "breakdown": breakdown,
        "normalizedMonthly": {
            "sales": [
                {
                    **row,
                    "amount": int(round(row["amount"])),
                    "dailyAverage": _round(row["dailyAverage"], 2),
                }
                for row in sales_daily_rows
            ],
            "expenses": [
                {
                    **row,
                    "amount": int(round(row["amount"])),
                    "dailyAverage": _round(row["dailyAverage"], 2),
                }
                for row in expense_daily_rows
            ],
            "losses": [
                {
                    **row,
                    "amount": int(round(row["amount"])),
                    "dailyAverage": _round(row["dailyAverage"], 2),
                }
                for row in loss_daily_rows
            ],
        },
    }
