import os
from dataclasses import dataclass


SUPPORTED_LLM_MODE = "gemini"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class LlmConfigurationError(RuntimeError):
    """Raised when the real Gemini execution environment is incomplete."""


@dataclass(frozen=True)
class GeminiSettings:
    diagnosis_mode: str
    performance_mode: str
    api_key: str | None
    model: str

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key)

    @property
    def diagnosis_ready(self) -> bool:
        return self.diagnosis_mode == SUPPORTED_LLM_MODE and self.has_api_key and bool(self.model)

    @property
    def performance_ready(self) -> bool:
        return self.performance_mode == SUPPORTED_LLM_MODE and self.has_api_key and bool(self.model)


def _normalize_mode(value: str | None) -> str:
    return (value or SUPPORTED_LLM_MODE).strip().lower()


def get_gemini_settings() -> GeminiSettings:
    diagnosis_mode = _normalize_mode(os.getenv("DIAGNOSIS_LLM_MODE"))
    performance_mode = _normalize_mode(
        os.getenv("PERFORMANCE_LLM_MODE", diagnosis_mode)
    )
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip() or None
    model = (os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip()

    return GeminiSettings(
        diagnosis_mode=diagnosis_mode,
        performance_mode=performance_mode,
        api_key=api_key,
        model=model,
    )


def validate_gemini_settings(feature: str) -> GeminiSettings:
    settings = get_gemini_settings()

    if feature == "diagnosis":
        mode = settings.diagnosis_mode
    elif feature == "performance":
        mode = settings.performance_mode
    else:
        raise ValueError(f"Unknown LLM feature: {feature}")

    if mode != SUPPORTED_LLM_MODE:
        raise LlmConfigurationError(
            f"{feature} LLM mode must be '{SUPPORTED_LLM_MODE}', but was '{mode}'. "
            "Mock mode is not supported by runtime endpoints."
        )

    if not settings.api_key:
        raise LlmConfigurationError("GEMINI_API_KEY is missing.")

    if not settings.model:
        raise LlmConfigurationError("GEMINI_MODEL is empty.")

    return settings


def get_configuration_issues() -> list[str]:
    settings = get_gemini_settings()
    issues: list[str] = []

    if settings.diagnosis_mode != SUPPORTED_LLM_MODE:
        issues.append("DIAGNOSIS_LLM_MODE must be gemini")
    if settings.performance_mode != SUPPORTED_LLM_MODE:
        issues.append("PERFORMANCE_LLM_MODE must be gemini")
    if not settings.api_key:
        issues.append("GEMINI_API_KEY is missing")
    if not settings.model:
        issues.append("GEMINI_MODEL is empty")

    return issues
