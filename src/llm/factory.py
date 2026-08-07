"""Factory selecting the configured LLM provider."""
from src.core.config import get_settings
from src.core.exceptions import LLMProviderError
from src.llm.base import BaseLLMProvider


def get_llm_provider() -> BaseLLMProvider:
    settings = get_settings()
    if settings.llm_provider == "anthropic":
        from src.llm.anthropic_provider import AnthropicMeetingAnalyzer

        return AnthropicMeetingAnalyzer()
    if settings.llm_provider == "openai":
        from src.llm.openai_provider import OpenAIMeetingAnalyzer

        return OpenAIMeetingAnalyzer()
    raise LLMProviderError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")
