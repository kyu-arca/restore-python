from typing import Any

from app.prompt_catalog import resolve_category_prompt_config


def _normalize_code(value: Any) -> str | None:
    if value is None:
        return None

    text = str(value).strip().upper()
    return text or None


def resolve_prompt_context_from_business(
    business_category: str | None,
    business_type: str | None = None,
) -> dict[str, str | None]:
    normalized_category = _normalize_code(business_category)
    normalized_operation_type = _normalize_code(business_type)

    if normalized_category is None:
        raise ValueError("businessCategory가 비어 있습니다.")

    profile_key, config = resolve_category_prompt_config(normalized_category)

    return {
        "industry_group": config["industry_group"],
        "business_type": profile_key,
        "business_category": normalized_category,
        "operation_type": normalized_operation_type,
        "industry_prompt": config["industry_prompt"],
        "profile_prompt": config["profile_prompt"],
    }


def resolve_prompt_context_from_user_data(user_data: dict | None) -> dict[str, str | None]:
    user_data = user_data or {}
    business_context = user_data.get("business_context") or {}

    return resolve_prompt_context_from_business(
        business_category=business_context.get("business_category")
        or business_context.get("raw_business_category"),
        business_type=business_context.get("operation_type")
        or business_context.get("raw_business_type"),
    )
