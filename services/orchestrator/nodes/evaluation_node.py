"""Evaluation agent node - evaluates and ranks creatives."""

import json
import re
from pathlib import Path
from typing import Dict, Any, List
import structlog

from shared.providers.factory import ProviderFactory
from shared.config import get_config
from shared.models.schemas import Evaluation, ImageData

logger = structlog.get_logger(__name__)


async def evaluation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate images using VLM and rank by pCTR."""
    images_data = state.get("images", [])
    prompts = state.get("prompts", [])
    
    if not images_data:
        logger.error("No images provided for evaluation")
        raise ValueError("No images provided")
    
    logger.info("Starting evaluation", num_images=len(images_data))
    
    # Create VLM provider
    vlm_provider = ProviderFactory.create_vlm_provider()
    
    config = get_config()
    evaluations: List[Evaluation] = []
    
    try:
        # Few-shot examples for evaluation
        few_shot_prompt = """You are an expert creative evaluator. Your task is to evaluate advertising creatives and predict their Click-Through Rate (pCTR) on a scale from 0.0 to 1.0.

Evaluation criteria:
- Visual appeal and composition
- Clarity of message
- Emotional impact
- Relevance to target audience
- Professional quality

Respond in JSON format:
{
  "pctr": 0.85,
  "reasoning": "Detailed explanation of the score"
}

Examples:
- High quality, clear message, strong visual appeal: pCTR 0.8-1.0
- Good quality but some issues: pCTR 0.5-0.8
- Poor quality or unclear: pCTR 0.0-0.5"""

        # Evaluate each image
        for img_data in images_data:
            image_path = Path(img_data["file_path"])
            prompt_text = img_data["prompt"]
            
            if not image_path.exists():
                logger.warning("Image file not found", path=str(image_path))
                continue
            
            logger.info("Evaluating image", image_path=str(image_path))
            
            try:
                # Read image
                with open(image_path, "rb") as f:
                    image_bytes = f.read()
                
                # Create evaluation prompt
                eval_prompt = f"""{few_shot_prompt}

Now evaluate this creative:
Prompt used: {prompt_text}

Provide your evaluation in JSON format."""
                
                # Analyze image
                analysis = await vlm_provider.analyze_image(image_bytes, eval_prompt)
                
                # Parse JSON from response
                try:
                    # Try to extract JSON from response
                    json_match = re.search(r'\{[^}]+\}', analysis, re.DOTALL)
                    if json_match:
                        eval_data = json.loads(json_match.group())
                    else:
                        # Fallback: try parsing entire response
                        eval_data = json.loads(analysis)
                    
                    pctr = float(eval_data.get("pctr", 0.5))
                    reasoning = eval_data.get("reasoning", analysis)
                    
                    # Clamp pCTR to valid range
                    pctr = max(config.evaluation.pctr_scale, min(config.evaluation.pctr_max, pctr))
                    
                except (json.JSONDecodeError, ValueError, KeyError) as e:
                    logger.warning("Failed to parse evaluation JSON", error=str(e), response=analysis)
                    # Fallback: extract pCTR from text
                    pctr_match = re.search(r'pctr["\']?\s*[:=]\s*([0-9.]+)', analysis, re.IGNORECASE)
                    if pctr_match:
                        pctr = float(pctr_match.group(1))
                    else:
                        pctr = 0.5  # Default score
                    reasoning = analysis
                
                # Create evaluation
                evaluation = Evaluation(
                    image_path=str(image_path),
                    prompt=prompt_text,
                    pctr=pctr,
                    reasoning=reasoning,
                    is_best=False
                )
                evaluations.append(evaluation)
                
                logger.info("Image evaluated", image_path=str(image_path), pctr=pctr)
            
            except Exception as e:
                logger.error("Evaluation failed for image", image_path=str(image_path), error=str(e))
                # Continue with other images
                continue
        
        if not evaluations:
            raise RuntimeError("No evaluations were completed successfully")
        
        # Rank evaluations by pCTR
        evaluations.sort(key=lambda e: e.pctr, reverse=True)
        
        # Mark best creative
        if evaluations:
            evaluations[0].is_best = True
        
        logger.info("Evaluation completed", num_evaluations=len(evaluations), best_pctr=evaluations[0].pctr if evaluations else None)
        
        return {
            "evaluations": [eval.model_dump() for eval in evaluations],
            "best_creative": evaluations[0].model_dump() if evaluations else None,
            "status": "evaluation_completed"
        }
    
    finally:
        if hasattr(vlm_provider, 'close'):
            await vlm_provider.close()




