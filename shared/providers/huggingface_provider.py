"""HuggingFace provider implementation for image generation."""

from typing import Optional, Dict, Any
import httpx
import structlog

from shared.providers.base import BaseImageProvider
from shared.config import get_config

logger = structlog.get_logger(__name__)


class HuggingFaceImageProvider(BaseImageProvider):
    """HuggingFace Inference API provider for image generation."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize HuggingFace image provider."""
        if config is None:
            config = get_config().get_image_config()
        
        self.api_key = config.get("api_key")
        self.model = config.get("model", "stabilityai/stable-diffusion-xl-base-1.0")
        self.api_base = config.get("api_base", "https://api-inference.huggingface.co/models")
        self.default_width = config.get("width", 1024)
        self.default_height = config.get("height", 1024)
        self.num_inference_steps = config.get("num_inference_steps", 30)
        
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        self.client = httpx.AsyncClient(
            headers=headers,
            timeout=300.0  # 5 minutes for image generation
        )

    async def generate_image(
        self,
        prompt: str,
        width: Optional[int] = None,
        height: Optional[int] = None,
        **kwargs
    ) -> bytes:
        """Generate image from prompt using HuggingFace Inference API."""
        url = f"{self.api_base}/{self.model}"
        
        payload = {
            "inputs": prompt,
            "parameters": {
                "width": width or self.default_width,
                "height": height or self.default_height,
                "num_inference_steps": self.num_inference_steps,
            }
        }

        logger.info(
            "Generating image with HuggingFace",
            model=self.model,
            prompt_length=len(prompt),
            dimensions=f"{width or self.default_width}x{height or self.default_height}"
        )
        
        try:
            response = await self.client.post(url, json=payload)
            
            # Handle rate limiting
            if response.status_code == 503:
                # Model might be loading, wait and retry
                logger.warning("Model is loading, waiting...")
                import asyncio
                await asyncio.sleep(30)
                response = await self.client.post(url, json=payload)
            
            response.raise_for_status()
            
            # HuggingFace returns image bytes directly
            image_bytes = response.content
            
            logger.info("Image generated successfully", size_bytes=len(image_bytes))
            return image_bytes
        
        except httpx.HTTPError as e:
            logger.error("HuggingFace API error", error=str(e), status_code=response.status_code if 'response' in locals() else None)
            raise RuntimeError(f"HuggingFace API error: {e}") from e

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()




