"""Concept agent node - generates prompts from brief."""

import json
from typing import Dict, Any
import structlog

from shared.providers.factory import ProviderFactory
from shared.config import get_config

logger = structlog.get_logger(__name__)


async def concept_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate detailed prompts from brief using LLM."""
    brief = state.get("brief", "")
    config = get_config()
    num_prompts = config.generation.num_prompts
    
    logger.info("Starting concept generation", brief_length=len(brief), num_prompts=num_prompts)
    
    # Create LLM provider
    llm_provider = ProviderFactory.create_llm_provider()
    
    try:
        # Construct prompt for concept generation
        system_prompt = """You are a creative prompt generator for image generation. 
Your task is to transform a creative brief into detailed, specific prompts for Stable Diffusion XL.

Each prompt should be:
- Detailed and specific
- Include style, composition, colors, mood
- Ready to use for SDXL image generation
- Unique and varied

Return a JSON array of exactly {num_prompts} prompt strings."""

        user_prompt = f"""Brief: {brief}

Generate {num_prompts} detailed, unique prompts for image generation based on this brief.
Return only a JSON array of strings, like: ["prompt 1", "prompt 2", ...]"""

        full_prompt = f"{system_prompt.format(num_prompts=num_prompts)}\n\n{user_prompt}"
        
        # Generate prompts
        response = await llm_provider.generate_json(full_prompt)
        
        # Extract prompts from response
        if isinstance(response, dict):
            # If response is wrapped in a dict, try common keys
            prompts = response.get("prompts") or response.get("prompt_list") or list(response.values())[0]
        elif isinstance(response, list):
            prompts = response
        else:
            raise ValueError(f"Unexpected response format: {type(response)}")
        
        # Ensure we have the right number of prompts
        if len(prompts) > num_prompts:
            prompts = prompts[:num_prompts]
        elif len(prompts) < num_prompts:
            logger.warning("Generated fewer prompts than requested", requested=num_prompts, got=len(prompts))
        
        logger.info("Concept generation completed", num_prompts=len(prompts))
        
        return {
            "prompts": prompts,
            "status": "concept_completed"
        }
    
    except Exception as e:
        logger.error("Concept generation failed", error=str(e))
        raise
    
    finally:
        if hasattr(llm_provider, 'close'):
            await llm_provider.close()

