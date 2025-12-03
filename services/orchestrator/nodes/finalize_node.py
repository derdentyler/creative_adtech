"""Finalize node - saves results and generates report."""

from typing import Dict, Any
import structlog

from shared.database.session import SessionLocal
from shared.database.repositories import (
    CampaignRepository,
    PromptRepository,
    ImageRepository,
    EvaluationRepository
)

logger = structlog.get_logger(__name__)


async def finalize_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Finalize workflow - save to database and generate report."""
    campaign_id = state.get("campaign_id")
    brief = state.get("brief", "")
    prompts = state.get("prompts", [])
    images_data = state.get("images", [])
    evaluations_data = state.get("evaluations", [])
    best_creative = state.get("best_creative")
    
    logger.info("Finalizing workflow", campaign_id=campaign_id)
    
    db = SessionLocal()
    try:
            # Update campaign status
            CampaignRepository.update_status(db, campaign_id, "completed")
            
            # Save prompts
            if prompts:
                PromptRepository.create_batch(db, campaign_id, prompts)
            
            # Get prompts from DB to link images
            db_prompts = PromptRepository.get_by_campaign(db, campaign_id)
            prompt_map = {p.order: p.id for p in db_prompts}
            
            # Save images
            for img_data in images_data:
                prompt_order = img_data.get("prompt_order", 1)
                prompt_id = prompt_map.get(prompt_order - 1)  # order is 1-indexed
                if prompt_id:
                    ImageRepository.create(
                        db,
                        prompt_id=prompt_id,
                        campaign_id=campaign_id,
                        file_path=img_data["file_path"]
                    )
            
            # Get images from DB to link evaluations
            db_images = ImageRepository.get_by_campaign(db, campaign_id)
            image_path_map = {img.file_path: img.id for img in db_images}
            
            # Save evaluations
            best_eval_id = None
            for eval_data in evaluations_data:
                image_path = eval_data["image_path"]
                image_id = image_path_map.get(image_path)
                if image_id:
                    evaluation = EvaluationRepository.create(
                        db,
                        image_id=image_id,
                        campaign_id=campaign_id,
                        pctr=eval_data["pctr"],
                        reasoning=eval_data["reasoning"],
                        is_best=eval_data.get("is_best", False)
                    )
                    if eval_data.get("is_best", False):
                        best_eval_id = evaluation.id
            
            # Mark best evaluation
            if best_eval_id:
                EvaluationRepository.mark_best(db, campaign_id, best_eval_id)
            
            logger.info("Workflow finalized successfully", campaign_id=campaign_id)
            
            return {
                "status": "completed"
            }
        
    except Exception as e:
        logger.error("Finalization failed", campaign_id=campaign_id, error=str(e))
        CampaignRepository.update_status(db, campaign_id, "failed")
        raise
    finally:
        db.close()

