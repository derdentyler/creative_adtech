"""Provider factory for creating provider instances."""

from typing import Optional, Dict, Any
import structlog

from shared.providers.base import BaseLLMProvider, BaseImageProvider, BaseVLMProvider
from shared.providers.ollama_provider import OllamaLLMProvider, OllamaVLMProvider
from shared.providers.huggingface_provider import HuggingFaceImageProvider
from shared.config import get_config

logger = structlog.get_logger(__name__)


class ProviderFactory:
    """Factory for creating provider instances."""

    @staticmethod
    def create_llm_provider(
        provider_name: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> BaseLLMProvider:
        """Create LLM provider instance."""
        if provider_name is None:
            provider_name = get_config().providers.llm.default
        
        logger.info("Creating LLM provider", provider=provider_name)
        
        if provider_name == "ollama":
            return OllamaLLMProvider(config)
        else:
            raise ValueError(f"Unsupported LLM provider: {provider_name}")

    @staticmethod
    def create_image_provider(
        provider_name: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> BaseImageProvider:
        """Create image generation provider instance."""
        if provider_name is None:
            provider_name = get_config().providers.image.default
        
        logger.info("Creating image provider", provider=provider_name)
        
        if provider_name == "huggingface":
            return HuggingFaceImageProvider(config)
        else:
            raise ValueError(f"Unsupported image provider: {provider_name}")

    @staticmethod
    def create_vlm_provider(
        provider_name: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> BaseVLMProvider:
        """Create VLM provider instance."""
        if provider_name is None:
            provider_name = get_config().providers.vlm.default
        
        logger.info("Creating VLM provider", provider=provider_name)
        
        if provider_name == "ollama":
            return OllamaVLMProvider(config)
        else:
            raise ValueError(f"Unsupported VLM provider: {provider_name}")




