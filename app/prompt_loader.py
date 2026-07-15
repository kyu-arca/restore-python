import json
from pathlib import Path

from app.prompt_context import resolve_prompt_context_from_user_data

BASE_DIR = Path(__file__).resolve().parents[1]
PROMPT_DIR = BASE_DIR / "prompts"

COMMON_PROMPT = "diagnosis/common.txt"
RESPONSE_FORMAT_PROMPT = "diagnosis/response_format.txt"


def _read_prompt(relative_path: str) -> str:
    path = PROMPT_DIR / relative_path

    if not path.is_file():
        raise FileNotFoundError(f"프롬프트 파일을 찾을 수 없습니다: {relative_path}")

    return path.read_text(encoding="utf-8").strip()


def build_prompt_bundle(user_data: dict) -> dict:
    prompt_context = resolve_prompt_context_from_user_data(user_data)

    industry_file = prompt_context["industry_prompt"]
    profile_file = prompt_context["profile_prompt"]

    if industry_file is None or profile_file is None:
        raise ValueError("업종 프롬프트 설정이 올바르지 않습니다.")

    prompt_files = [
        COMMON_PROMPT,
        industry_file,
        profile_file,
        RESPONSE_FORMAT_PROMPT,
    ]

    sections = [
        ("[공통 지침]", _read_prompt(COMMON_PROMPT)),
        ("[업종군 지침]", _read_prompt(industry_file)),
        ("[세부 업종 지침]", _read_prompt(profile_file)),
        ("[사업장 분석 데이터]", json.dumps(user_data, ensure_ascii=False, indent=2)),
        ("[응답 형식]", _read_prompt(RESPONSE_FORMAT_PROMPT)),
    ]

    full_prompt = "\n\n".join(f"{title}\n{content}" for title, content in sections)

    return {
        "prompt_files": prompt_files,
        "industry_group": prompt_context["industry_group"],
        "business_type": prompt_context["business_type"],
        "business_category": prompt_context["business_category"],
        "operation_type": prompt_context["operation_type"],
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
