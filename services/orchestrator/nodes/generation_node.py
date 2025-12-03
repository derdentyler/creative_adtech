"""Generation agent node - generates images from prompts."""

import asyncio
from pathlib import Path
from typing import Dict, Any, List
import structlog

from shared.providers.factory import ProviderFactory
from shared.config import get_config
from shared.models.schemas import ImageData

logger = structlog.get_logger(__name__)


async def generation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate images from prompts using image provider."""
    prompts = state.get("prompts", [])
    campaign_id = state.get("campaign_id")
    
    if not prompts:
        logger.error("No prompts provided for generation")
        raise ValueError("No prompts provided")
    
    config = get_config()
    save_path = Path(config.generation.save_path)
    save_path.mkdir(parents=True, exist_ok=True)
    
    logger.info("Starting image generation", num_prompts=len(prompts))
    
    # Create image provider
    image_provider = ProviderFactory.create_image_provider()
    
    images: List[ImageData] = []
    
    try:
        # Generate images sequentially (HF API rate limits)
        for idx, prompt in enumerate(prompts):
            logger.info("Generating image", prompt_index=idx + 1, total=len(prompts))
            
            try:
                # Generate image
                image_bytes = await image_provider.generate_image(prompt)
                
                # Save image
                image_filename = f"campaign_{campaign_id}_prompt_{idx + 1}.png"
                image_path = save_path / image_filename
                
                with open(image_path, "wb") as f:
                    f.write(image_bytes)
                
                # Create image data
                image_data = ImageData(
                    file_path=str(image_path),
                    prompt=prompt,
                    prompt_order=idx + 1
                )
                images.append(image_data)
                
                logger.info("Image generated successfully", image_path=str(image_path))
                
                # Small delay to respect rate limits
                if idx < len(prompts) - 1:
                    await asyncio.sleep(2)
            
            except Exception as e:
                logger.error("Image generation failed for prompt", prompt_index=idx + 1, error=str(e))
                # Continue with other prompts
                continue
        
        if not images:
            raise RuntimeError("No images were generated successfully")
        
        logger.info("Image generation completed", num_images=len(images))
        
        return {
            "images": [img.model_dump() for img in images],
            "status": "generation_completed"
        }
    
    finally:
        if hasattr(image_provider, 'close'):
            await image_provider.close()




