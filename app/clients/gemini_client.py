import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from app.prompt_loader import build_prompt_bundle
from app.response_validator import normalize_llm_response

BASE_DIR = Path(__file__).resolve().parents[2]
LLM_LOG_DIR = BASE_DIR / "logs" / "llm"
LLM_LOG_DIR.mkdir(parents=True, exist_ok=True)


def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing")

    return genai.Client(api_key=api_key)


def get_gemini_model():
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def has_gemini_api_key():
    return bool(os.getenv("GEMINI_API_KEY"))


def save_llm_raw_text(raw_text: str, prefix: str = "gemini_raw") -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = LLM_LOG_DIR / f"{prefix}_{timestamp}.json"
    path.write_text(raw_text or "", encoding="utf-8")
    return str(path)


def parse_llm_json(raw_text: str) -> dict[str, Any]:
    if not raw_text:
        raise RuntimeError("Gemini response text is empty")

    cleaned = raw_text.strip()

    if cleaned.startswith("```json"):
        cleaned = cleaned.removeprefix("```json").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```").strip()
    if cleaned.endswith("```"):
        cleaned = cleaned.removesuffix("```").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as error:
        saved_path = save_llm_raw_text(raw_text, "gemini_invalid_json")
        print("===== Gemini invalid JSON saved =====")
        print(saved_path)
        print("JSON error:", repr(error))
        print("raw_text_tail:", raw_text[-1000:])
        print("=====================================")
        raise RuntimeError(
            f"Gemini response is not valid JSON. savedPath={saved_path}, error={error}"
        )


def call_gemini_v6(java_like_input: dict[str, Any]) -> tuple[dict[str, Any], str, dict[str, Any]]:
    prompt_bundle = build_prompt_bundle(
        user_data=java_like_input,
    )

    print("===== Prompt context =====")
    print({
        "industryGroup": prompt_bundle.get("industry_group"),
        "businessType": prompt_bundle.get("business_type"),
        "businessCategory": prompt_bundle.get("business_category"),
        "operationType": prompt_bundle.get("operation_type"),
        "promptFiles": prompt_bundle.get("prompt_files"),
    })
    print("==========================")

    client = get_gemini_client()

    response = client.models.generate_content(
        model=get_gemini_model(),
        contents=prompt_bundle["full_prompt"],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
            max_output_tokens=16384,
        ),
    )

    raw_text = response.text
    save_llm_raw_text(raw_text, "gemini_raw")

    parsed = parse_llm_json(raw_text)
    normalized = normalize_llm_response(parsed, java_like_input)

    return normalized, raw_text, prompt_bundle
