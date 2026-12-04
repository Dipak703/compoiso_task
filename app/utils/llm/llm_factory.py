from app.config.settings import get_settings
from app.core.http.api_error import ApiError
from app.utils.llm.anthropic_provider import AnthropicProvider
from app.utils.llm.llm_base import LLMProvider
from app.utils.llm.openai_provider import OpenAIProvider


def available_providers() -> list[dict]:
    settings = get_settings()
    providers = []
    if settings.anthropic_api_key.get_secret_value():
        providers.append({"name": "anthropic", "label": "Claude", "model": settings.anthropic_model})

    if settings.openai_api_key.get_secret_value() and settings.openai_model:
        providers.append({"name": "openai", "label": "OpenAI", "model": settings.openai_model})

    default = settings.llm_provider
    providers.sort(key=lambda item: item["name"] != default)

    return providers


def get_provider(name: str | None = None) -> LLMProvider:
    settings = get_settings()
    choice = name or settings.llm_provider
    configured = {item["name"] for item in available_providers()}
    if choice not in configured:
        if not configured:
            raise ApiError.service_unavailable("No LLM provider is configured. Add an API key to .env.")

        raise ApiError.bad_request(f"Provider '{choice}' is not configured")

    if choice == "openai":
        return OpenAIProvider(settings.openai_api_key.get_secret_value(), settings.openai_model)

    return AnthropicProvider(settings.anthropic_api_key.get_secret_value(), settings.anthropic_model, settings.anthropic_effort)
