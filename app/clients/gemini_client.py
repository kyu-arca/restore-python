import json
from typing import Any

from google import genai
from google.genai import types

from app.prompt_loader import build_prompt_bundle
from app.response_validator import normalize_llm_response
from app.settings import get_gemini_settings, validate_gemini_settings


def get_gemini_client(feature: str = "diagnosis"):
    settings = validate_gemini_settings(feature)
    return genai.Client(api_key=settings.api_key)


def get_gemini_model() -> str:
    return get_gemini_settings().model


def has_gemini_api_key() -> bool:
    return get_gemini_settings().has_api_key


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
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Gemini response is not valid JSON: {error}") from error

    if not isinstance(parsed, dict):
        raise RuntimeError("Gemini response JSON must be an object")

    return parsed


def call_gemini_v6(
    java_like_input: dict[str, Any],
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    prompt_bundle = build_prompt_bundle(user_data=java_like_input)
    client = get_gemini_client("diagnosis")

    response = client.models.generate_content(
        model=get_gemini_model(),
        contents=prompt_bundle["full_prompt"],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
            max_output_tokens=16384,
        ),
    )

    raw_text = response.text or ""
    parsed = parse_llm_json(raw_text)
    normalized = normalize_llm_response(parsed, java_like_input)

    return normalized, raw_text, prompt_bundle
