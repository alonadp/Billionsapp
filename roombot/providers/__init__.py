from .base import ImageProvider, ProviderError, TransientProviderError


def make_provider(settings) -> ImageProvider:
    if settings.provider == "gemini":
        from .gemini import GeminiProvider
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.request_timeout, model_final=settings.gemini_model_final or None)
    from .openai_images import OpenAIProvider
    return OpenAIProvider(settings.openai_api_key, settings.openai_model, settings.openai_quality, settings.request_timeout, quality_draft=settings.openai_quality_draft)


__all__ = ["ImageProvider", "ProviderError", "TransientProviderError", "make_provider"]
