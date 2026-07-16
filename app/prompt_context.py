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
    backend_category = _normalize_code(business_category)
    normalized_operation_type = _normalize_code(business_type)

    if backend_category is None:
        raise ValueError("businessCategory가 비어 있습니다.")

    profile_key, config = resolve_category_prompt_config(backend_category)

    return {
        "industry_group": config["industry_group"],
        # 기존 prompt input 호환 필드. 값은 Python canonical profile key로 통일한다.
        "business_type": profile_key,
        "business_category": profile_key,
        "backend_business_category": backend_category,
        "operation_type": normalized_operation_type,
        "industry_prompt": config["industry_prompt"],
        "profile_prompt": config["profile_prompt"],
    }


def resolve_prompt_context_from_user_data(user_data: dict | None) -> dict[str, str | None]:
    user_data = user_data or {}
    business_context = user_data.get("business_context") or {}

    return resolve_prompt_context_from_business(
        business_category=business_context.get("backend_business_category")
        or business_context.get("raw_business_category")
        or business_context.get("business_category"),
        business_type=business_context.get("operation_type")
        or business_context.get("raw_business_type"),
    )
