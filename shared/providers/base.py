"""Base provider interfaces."""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class BaseLLMProvider(ABC):
    """Base interface for LLM providers."""

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate text from prompt."""
        pass

    @abstractmethod
    async def generate_json(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate JSON response from prompt."""
        pass


class BaseImageProvider(ABC):
    """Base interface for image generation providers."""

    @abstractmethod
    async def generate_image(
        self,
        prompt: str,
        width: Optional[int] = None,
        height: Optional[int] = None,
        **kwargs
    ) -> bytes:
        """Generate image from prompt."""
        pass


class BaseVLMProvider(ABC):
    """Base interface for Vision-Language Model providers."""

    @abstractmethod
    async def analyze_image(
        self,
        image: bytes,
        prompt: str,
        temperature: Optional[float] = None,
        **kwargs
    ) -> str:
        """Analyze image and generate text response."""
        pass




