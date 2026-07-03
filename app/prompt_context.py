from typing import Any


CATEGORY_TO_PROMPT_CONTEXT = {
    # 음식/외식
    "CAFE": {
        "industry_group": "FOOD",
        "business_type": "CAFE",
    },
    "BAKERY": {
        "industry_group": "FOOD",
        "business_type": "BAKERY",
    },
    "RESTAURANT": {
        "industry_group": "FOOD",
        "business_type": "RESTAURANT",
    },
    "KOREAN_RESTAURANT": {
        "industry_group": "FOOD",
        "business_type": "RESTAURANT",
    },

    # 소매/상품판매
    "FLOWER_SHOP": {
        "industry_group": "RETAIL",
        "business_type": "FLOWER_SHOP",
    },

    # 미용/개인서비스
    "HAIR_SALON": {
        "industry_group": "BEAUTY",
        "business_type": "BEAUTY_SALON",
    },
    "BEAUTY_SALON": {
        "industry_group": "BEAUTY",
        "business_type": "BEAUTY_SALON",
    },

    # Spring BusinessCategory에 GUESTHOUSE가 추가되면 사용 가능
    "GUESTHOUSE": {
        "industry_group": "LODGING",
        "business_type": "GUESTHOUSE",
    },
}


def _normalize_code(value: Any) -> str | None:
    if value is None:
        return None

    text = str(value).strip().upper()
    if not text:
        return None

    return text


def resolve_prompt_context_from_business(
    business_category: str | None,
    business_type: str | None = None,
) -> dict[str, str | None]:
    normalized_category = _normalize_code(business_category)
    normalized_operation_type = _normalize_code(business_type)

    if normalized_category in CATEGORY_TO_PROMPT_CONTEXT:
        context = CATEGORY_TO_PROMPT_CONTEXT[normalized_category]

        return {
            "industry_group": context["industry_group"],
            "business_type": context["business_type"],
            "business_category": normalized_category,
            "operation_type": normalized_operation_type,
        }

    raise ValueError(
        "지원하지 않는 사업장 업종입니다. "
        f"businessCategory={business_category}, operationType={business_type}"
    )


def resolve_prompt_context_from_user_data(user_data: dict | None) -> dict[str, str | None]:
    user_data = user_data or {}
    business_context = user_data.get("business_context") or {}

    return resolve_prompt_context_from_business(
        business_category=business_context.get("business_category")
        or business_context.get("raw_business_category"),
        business_type=business_context.get("operation_type")
        or business_context.get("raw_business_type"),
    )
