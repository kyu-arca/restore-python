import os
from typing import Any

from google import genai
from google.genai import types

from app.prompt_loader import build_prompt_bundle
from app.response_validator import normalize_llm_response


def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing")

    return genai.Client(api_key=api_key)


def get_gemini_model():
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def has_gemini_api_key():
    return bool(os.getenv("GEMINI_API_KEY"))


def call_gemini_v6(java_like_input: dict[str, Any]) -> tuple[dict[str, Any], str, dict[str, Any]]:
    prompt_bundle = build_prompt_bundle(
        user_data=java_like_input,
    )

    print("===== Prompt context =====")
    print({
        "industryGroup": prompt_bundle.get("industry_group"),
        "businessType": prompt_bundle.get("business_type"),
        "promptFiles": prompt_bundle.get("prompt_files"),
    })
    print("==========================")

    client = get_gemini_client()

    response = client.models.generate_content(
        model=get_gemini_model(),
        contents=prompt_bundle["full_prompt"],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )

    raw_text = response.text

    if not raw_text:
        raise RuntimeError("Gemini response text is empty")

    normalized = normalize_llm_response(
        parsed_response=__import__("json").loads(raw_text),
        input_data=java_like_input,
    )

    return normalized, raw_text, prompt_bundle