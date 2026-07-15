REQUIRED_TOP_LEVEL_KEYS = [
    "diagnosis",
    "action_plan",
    "plan_tasks",
    "tracking_metrics",
    "data_limitations",
]

DAY_VALUES = {"MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"}
ALLOWED_ACTION_TYPES = {"MEASURE", "ANALYZE", "ADJUST", "TEST", "PROMOTE", "OPERATE", "REVIEW", "STANDARDIZE"}
ACTION_TYPE_ALIASES = {
    "CHECK": "REVIEW",
    "REDUCE": "ADJUST",
    "IMPROVE": "OPERATE",
}


def _safe_key_part(value):
    if value is None:
        return None
    text = str(value).strip().upper()
    text = "".join(ch if ch.isalnum() else "_" for ch in text)
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_") or None


def _default_metric_key(metric: dict) -> str:
    metric_key = _safe_key_part(metric.get("metric_key"))
    target_type = metric.get("related_target_type") or "OVERALL"
    target_id = metric.get("related_target_id")
    target_name = metric.get("related_target_name")
    suffix = _safe_key_part(target_id) or _safe_key_part(target_name)

    if metric_key:
        base = metric_key
    else:
        name = str(metric.get("metric_name") or "METRIC")
        if "객단가" in name:
            base = "AVERAGE_ORDER_VALUE"
        elif "주문" in name or "판매량" in name:
            base = "ORDER_COUNT"
        elif "매출" in name:
            base = "SALES_AMOUNT"
        elif "손실" in name or "폐기" in name:
            base = "LOSS_AMOUNT"
        else:
            base = "METRIC"
        base = f"{target_type}_{base}"

    if target_type in {"PRODUCT", "COMPONENT", "CATEGORY", "CHANNEL"} and suffix and not base.endswith("_" + suffix):
        base = f"{base}_{suffix}"
    return base


def normalize_llm_response(raw_response: dict, user_data: dict | None = None) -> dict:
    if not isinstance(raw_response, dict):
        raise ValueError("LLM 응답은 JSON 객체여야 합니다.")

    for key in REQUIRED_TOP_LEVEL_KEYS:
        if key not in raw_response:
            raise ValueError(f"LLM 응답에 필수 키가 없습니다: {key}")

    diagnosis = raw_response.get("diagnosis")
    if not isinstance(diagnosis, dict):
        raise ValueError("diagnosis는 객체여야 합니다.")

    if not isinstance(raw_response.get("action_plan"), dict):
        raise ValueError("action_plan은 객체여야 합니다.")

    if not isinstance(raw_response.get("plan_tasks"), list):
        raise ValueError("plan_tasks는 배열이어야 합니다.")

    if len(raw_response["plan_tasks"]) != 4:
        raise ValueError("plan_tasks는 1~4주차 총 4개여야 합니다.")

    if not isinstance(raw_response.get("tracking_metrics"), list):
        raise ValueError("tracking_metrics는 배열이어야 합니다.")

    if len(raw_response["tracking_metrics"]) < 4:
        raise ValueError("tracking_metrics는 최소 4개 이상이어야 합니다.")

    user_data = user_data or {}
    business_context = user_data.get("business_context", {})
    operating_days = set(business_context.get("operating_days") or DAY_VALUES)
    closed_days = set(business_context.get("closed_days") or [])

    if not operating_days <= DAY_VALUES:
        raise ValueError("사용자 데이터의 operating_days 값이 올바르지 않습니다.")
    if not closed_days <= DAY_VALUES:
        raise ValueError("사용자 데이터의 closed_days 값이 올바르지 않습니다.")

    products = user_data.get("product_aggregates") or []
    product_by_id = {p.get("product_id"): p for p in products if p.get("product_id") is not None}
    product_names = {p.get("product_name") for p in products if p.get("product_name")}

    components = user_data.get("component_aggregates") or []
    component_by_id = {c.get("component_id"): c for c in components if c.get("component_id") is not None}
    component_names = {c.get("component_name") for c in components if c.get("component_name")}
    loss_targets = (user_data.get("loss_aggregates") or {}).get("by_target") or []
    component_loss_target_by_name = {
        item.get("target_name") or item.get("component_name"): item
        for item in loss_targets
        if item.get("target_type") == "COMPONENT" and (item.get("target_name") or item.get("component_name"))
    }

    analysis_period = (user_data.get("analysis_period") or {}).get("period_type") or "ANALYSIS_PERIOD_TOTAL"

    # tracking_metrics 보정 및 검증을 먼저 수행해 daily_tasks related_metric_keys를 연결한다.
    seen_metric_keys = set()
    has_sales_or_product_metric = False
    normalized_metric_keys = []

    for metric in raw_response["tracking_metrics"]:
        if not isinstance(metric, dict):
            raise ValueError("tracking_metrics의 각 항목은 객체여야 합니다.")

        target_type = metric.get("related_target_type")
        metric_name = str(metric.get("metric_name") or "")

        if target_type == "PRODUCT":
            if metric.get("related_product_id") is None and metric.get("related_target_id") is not None:
                metric["related_product_id"] = metric.get("related_target_id")
            if not metric.get("related_product_name") and metric.get("related_target_name"):
                metric["related_product_name"] = metric.get("related_target_name")
            if metric.get("related_product_id") is None or not metric.get("related_product_name"):
                raise ValueError(f"PRODUCT tracking_metric에는 related_product_id/name이 필요합니다: {metric_name}")
            if metric.get("related_product_id") not in product_by_id:
                raise ValueError(f"PRODUCT tracking_metric의 related_product_id가 입력 상품 목록에 없습니다: {metric.get('related_product_id')}")
            if metric.get("related_product_name") not in product_names:
                raise ValueError(f"PRODUCT tracking_metric의 related_product_name이 입력 상품 목록에 없습니다: {metric.get('related_product_name')}")
            has_sales_or_product_metric = True

        if target_type == "COMPONENT":
            target_name = metric.get("related_target_name")
            target_id = metric.get("related_target_id")

            if target_name and target_name not in component_names:
                loss_target = component_loss_target_by_name.get(target_name)
                if loss_target and loss_target.get("target_id") in component_by_id:
                    target_id = loss_target.get("target_id")
                    metric["related_target_id"] = target_id
                    metric["related_target_name"] = component_by_id[target_id].get("component_name")
                    target_name = metric.get("related_target_name")

            if target_id is not None and target_id not in component_by_id:
                raise ValueError(f"COMPONENT tracking_metric의 related_target_id가 입력 구성품 목록에 없습니다: {metric.get('related_target_id')}")
            if target_name and target_name not in component_names:
                raise ValueError(f"COMPONENT tracking_metric의 related_target_name이 입력 구성품 목록에 없습니다: {metric.get('related_target_name')}")

        if target_type == "CHANNEL":
            has_sales_or_product_metric = True

        if any(word in metric_name for word in ["매출", "주문", "객단가", "판매"]):
            has_sales_or_product_metric = True

        metric_key = _default_metric_key(metric)
        original = metric_key
        idx = 2
        while metric_key in seen_metric_keys:
            metric_key = f"{original}_{idx}"
            idx += 1
        metric["metric_key"] = metric_key
        seen_metric_keys.add(metric_key)
        normalized_metric_keys.append(metric_key)

        metric.setdefault("baseline_period", "LAST_COMPLETED_MONTH" if "월별" in metric_name else analysis_period)

    if not has_sales_or_product_metric:
        raise ValueError("tracking_metrics에는 판매/주문/객단가/상품 성과를 확인할 수 있는 지표가 최소 1개 필요합니다.")

    seen_weeks = set()
    used_action_types = []
    for task in raw_response["plan_tasks"]:
        if not isinstance(task, dict):
            raise ValueError("plan_tasks의 각 항목은 객체여야 합니다.")

        week_no = task.get("week_no")
        if week_no not in {1, 2, 3, 4}:
            raise ValueError(f"plan_tasks.week_no는 1~4 중 하나여야 합니다. 현재 값: {week_no}")
        if week_no in seen_weeks:
            raise ValueError(f"plan_tasks에 {week_no}주차가 중복되었습니다.")
        seen_weeks.add(week_no)

        task.setdefault("week_title", task.get("task_title", ""))
        task.setdefault("week_goal", task.get("task_description", ""))

        action_type = task.get("action_type")
        if action_type in ACTION_TYPE_ALIASES:
            action_type = ACTION_TYPE_ALIASES[action_type]
            task["action_type"] = action_type
        if action_type and action_type not in ALLOWED_ACTION_TYPES:
            raise ValueError(f"{week_no}주차 action_type 값이 올바르지 않습니다: {action_type}")
        if action_type:
            used_action_types.append(action_type)

        daily_tasks = task.get("daily_tasks")
        if not isinstance(daily_tasks, list):
            raise ValueError(f"{week_no}주차 plan_task에는 daily_tasks 배열이 필요합니다.")
        if len(daily_tasks) != 3:
            raise ValueError(f"{week_no}주차 daily_tasks는 정확히 3개여야 합니다. 현재 {len(daily_tasks)}개입니다.")

        seen_daily_days = set()
        for daily in daily_tasks:
            if not isinstance(daily, dict):
                raise ValueError(f"{week_no}주차 daily_tasks의 각 항목은 객체여야 합니다.")

            day = daily.get("day_of_week")
            if day not in DAY_VALUES:
                raise ValueError(f"{week_no}주차 daily_tasks.day_of_week는 MON~SUN 중 하나여야 합니다. 현재 값: {day}")
            if day not in operating_days:
                raise ValueError(f"{week_no}주차 daily_tasks에 영업일이 아닌 요일이 포함되었습니다: {day}")
            if day in closed_days:
                raise ValueError(f"{week_no}주차 daily_tasks에 휴업일이 포함되었습니다: {day}")
            if day in seen_daily_days:
                raise ValueError(f"{week_no}주차 daily_tasks에 같은 요일이 중복되었습니다: {day}")
            seen_daily_days.add(day)

            daily.setdefault("related_metric", task.get("target_metric", ""))
            keys = daily.get("related_metric_keys")
            if not isinstance(keys, list) or not keys:
                # 이름이 비슷한 metric을 찾고, 없으면 첫 추적 지표로 연결한다.
                label = str(daily.get("related_metric") or task.get("target_metric") or "")
                matched = [m["metric_key"] for m in raw_response["tracking_metrics"] if m.get("metric_name") and str(m.get("metric_name")) in label]
                daily["related_metric_keys"] = matched[:2] or normalized_metric_keys[:1]
            else:
                invalid = [key for key in keys if key not in seen_metric_keys]
                if invalid:
                    # 화면 표시가 깨지지 않도록 유효하지 않은 키는 첫 번째 추적 지표로 대체한다.
                    daily["related_metric_keys"] = [key for key in keys if key in seen_metric_keys] or normalized_metric_keys[:1]

    if used_action_types and set(used_action_types) <= {"MEASURE", "ANALYZE"}:
        raise ValueError("실행계획이 기록/분석 중심으로만 구성되었습니다. ADJUST, TEST, PROMOTE, OPERATE, REVIEW, STANDARDIZE 중 일부가 필요합니다.")

    diagnosis.setdefault("key_findings", [])
    diagnosis.setdefault("problem_candidates", [])
    diagnosis.setdefault("data_limitations", [])

    return raw_response
