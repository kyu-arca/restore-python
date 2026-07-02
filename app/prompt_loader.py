import json
from pathlib import Path

from app.prompt_context import resolve_prompt_context_from_user_data

BASE_DIR = Path(__file__).resolve().parents[1]
PROMPT_DIR = BASE_DIR / "prompts"

INDUSTRY_PROMPT_MAP = {
    "FOOD": "industry_food_prompt.txt",
    "BEAUTY": "industry_beauty_prompt.txt",
    "LODGING": "industry_lodging_prompt.txt",
    "RETAIL": "industry_retail_prompt.txt",
}

PROFILE_PROMPT_MAP = {
    "CAFE": "profile_cafe.txt",
    "BAKERY": "profile_bakery.txt",
    "RESTAURANT": "profile_restaurant.txt",
    "FLOWER_SHOP": "profile_flower_shop.txt",
    "BEAUTY_SALON": "profile_beauty_salon.txt",
    "GUESTHOUSE": "profile_guesthouse.txt",
}


def _read_prompt(filename: str) -> str:
    path = PROMPT_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"프롬프트 파일을 찾을 수 없습니다: {filename}")

    return path.read_text(encoding="utf-8").strip()


def build_prompt_bundle(user_data: dict) -> dict:
    prompt_context = resolve_prompt_context_from_user_data(user_data)

    industry_group = prompt_context["industry_group"]
    business_type = prompt_context["business_type"]

    common_file = "common_prompt.txt"
    industry_file = INDUSTRY_PROMPT_MAP.get(industry_group)
    profile_file = PROFILE_PROMPT_MAP.get(business_type)
    response_format_file = "response_format.txt"

    if not industry_file:
        raise ValueError(f"지원하지 않는 업종군입니다: {industry_group}")

    if not profile_file:
        raise ValueError(f"지원하지 않는 세부 업종입니다: {business_type}")

    prompt_files = [
        common_file,
        industry_file,
        profile_file,
        response_format_file,
    ]

    sections = [
        ("[공통 프롬프트]", _read_prompt(common_file)),
        ("[업종군 프롬프트]", _read_prompt(industry_file)),
        ("[세부 업종 프로필]", _read_prompt(profile_file)),
        ("[사용자 가게 데이터]", json.dumps(user_data, ensure_ascii=False, indent=2)),
        ("[응답 형식]", _read_prompt(response_format_file)),
    ]

    full_prompt = "\n\n".join(f"{title}\n{content}" for title, content in sections)

    return {
        "prompt_files": prompt_files,
        "industry_group": industry_group,
        "business_type": business_type,
        "business_category": prompt_context.get("business_category"),
        "operation_type": prompt_context.get("operation_type"),
        "user_data": user_data,
        "full_prompt": full_prompt,
        "messages": [
            {
                "role": "system",
                "content": (
                    "너는 re:store 서비스의 소상공인 경영 진단 및 실행계획 생성 AI다. "
                    "반드시 제공된 데이터와 지시사항 안에서만 답한다."
                ),
            },
            {
                "role": "user",
                "content": full_prompt,
            },
        ],
    }