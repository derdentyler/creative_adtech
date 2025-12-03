"""Ollama provider implementation for LLM and VLM."""

import json
import base64
from typing import Optional, Dict, Any
import httpx
import structlog

from shared.providers.base import BaseLLMProvider, BaseVLMProvider
from shared.config import get_config

logger = structlog.get_logger(__name__)


class OllamaLLMProvider(BaseLLMProvider):
    """Ollama LLM provider."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Ollama LLM provider."""
        if config is None:
            config = get_config().get_llm_config()
        
        self.base_url = config.get("base_url", "http://ollama:11434")
        self.model = config.get("model", "mistral:7b-instruct-q4_K_M")
        self.default_temperature = config.get("temperature", 0.7)
        self.default_max_tokens = config.get("max_tokens", 2000)
        self.client = httpx.AsyncClient(timeout=300.0)  # 5 minutes for generation

    async def generate_text(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate text from prompt using Ollama."""
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature or self.default_temperature,
                "num_predict": max_tokens or self.default_max_tokens,
            }
        }

        logger.info("Generating text with Ollama", model=self.model, prompt_length=len(prompt))
        
        try:
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()
            generated_text = result.get("response", "")
            
            logger.info("Text generated successfully", length=len(generated_text))
            return generated_text.strip()
        
        except httpx.HTTPError as e:
            logger.error("Ollama API error", error=str(e))
            raise RuntimeError(f"Ollama API error: {e}") from e

    async def generate_json(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate JSON response from prompt."""
        # Add JSON format instruction to prompt
        json_prompt = f"{prompt}\n\nRespond with valid JSON only, no additional text."
        
        text = await self.generate_text(json_prompt, temperature=temperature, **kwargs)
        
        try:
            # Try to extract JSON from response
            # Remove markdown code blocks if present
            text = text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.error("Failed to parse JSON response", error=str(e), response=text)
            raise ValueError(f"Invalid JSON response: {e}") from e

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()


class OllamaVLMProvider(BaseVLMProvider):
    """Ollama VLM provider using LLaVA."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Ollama VLM provider."""
        if config is None:
            config = get_config().get_vlm_config()
        
        self.base_url = config.get("base_url", "http://ollama:11434")
        self.model = config.get("model", "llava:7b-v1.6-mistral-q4_K_M")
        self.default_temperature = config.get("temperature", 0.3)
        self.default_max_tokens = config.get("max_tokens", 1000)
        self.client = httpx.AsyncClient(timeout=300.0)

    async def analyze_image(
        self,
        image: bytes,
        prompt: str,
        temperature: Optional[float] = None,
        **kwargs
    ) -> str:
        """Analyze image and generate text response using Ollama LLaVA."""
        url = f"{self.base_url}/api/generate"
        
        # Encode image to base64
        image_base64 = base64.b64encode(image).decode("utf-8")
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": [image_base64],
            "stream": False,
            "options": {
                "temperature": temperature or self.default_temperature,
                "num_predict": self.default_max_tokens,
            }
        }

        logger.info("Analyzing image with Ollama LLaVA", model=self.model, image_size=len(image))
        
        try:
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()
            analysis = result.get("response", "")
            
            logger.info("Image analysis completed", response_length=len(analysis))
            return analysis.strip()
        
        except httpx.HTTPError as e:
            logger.error("Ollama VLM API error", error=str(e))
            raise RuntimeError(f"Ollama VLM API error: {e}") from e

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()




