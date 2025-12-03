"""Repository pattern for database operations."""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import structlog

from shared.database.models import Campaign, Prompt, Image, Evaluation

logger = structlog.get_logger(__name__)


class CampaignRepository:
    """Repository for campaign operations."""

    @staticmethod
    def create(db: Session, brief: str, status: str = "pending") -> Campaign:
        """Create a new campaign."""
        campaign = Campaign(brief=brief, status=status)
        db.add(campaign)
        db.commit()
        db.refresh(campaign)
        logger.info("Campaign created", campaign_id=campaign.id)
        return campaign

    @staticmethod
    def get_by_id(db: Session, campaign_id: int) -> Optional[Campaign]:
        """Get campaign by ID."""
        return db.query(Campaign).filter(Campaign.id == campaign_id).first()

    @staticmethod
    def update_status(db: Session, campaign_id: int, status: str) -> Optional[Campaign]:
        """Update campaign status."""
        campaign = CampaignRepository.get_by_id(db, campaign_id)
        if campaign:
            campaign.status = status
            db.commit()
            db.refresh(campaign)
            logger.info("Campaign status updated", campaign_id=campaign_id, status=status)
        return campaign

    @staticmethod
    def list_all(db: Session, limit: int = 100) -> List[Campaign]:
        """List all campaigns."""
        return db.query(Campaign).order_by(desc(Campaign.created_at)).limit(limit).all()


class PromptRepository:
    """Repository for prompt operations."""

    @staticmethod
    def create_batch(
        db: Session,
        campaign_id: int,
        prompts: List[str]
    ) -> List[Prompt]:
        """Create multiple prompts for a campaign."""
        prompt_objects = [
            Prompt(campaign_id=campaign_id, text=text, order=idx)
            for idx, text in enumerate(prompts)
        ]
        db.add_all(prompt_objects)
        db.commit()
        for p in prompt_objects:
            db.refresh(p)
        logger.info("Prompts created", campaign_id=campaign_id, count=len(prompts))
        return prompt_objects

    @staticmethod
    def get_by_campaign(db: Session, campaign_id: int) -> List[Prompt]:
        """Get all prompts for a campaign."""
        return db.query(Prompt).filter(Prompt.campaign_id == campaign_id).order_by(Prompt.order).all()


class ImageRepository:
    """Repository for image operations."""

    @staticmethod
    def create(
        db: Session,
        prompt_id: int,
        campaign_id: int,
        file_path: str
    ) -> Image:
        """Create an image record."""
        image = Image(
            prompt_id=prompt_id,
            campaign_id=campaign_id,
            file_path=file_path
        )
        db.add(image)
        db.commit()
        db.refresh(image)
        logger.info("Image created", image_id=image.id, file_path=file_path)
        return image

    @staticmethod
    def get_by_campaign(db: Session, campaign_id: int) -> List[Image]:
        """Get all images for a campaign."""
        return db.query(Image).filter(Image.campaign_id == campaign_id).all()

    @staticmethod
    def get_by_id(db: Session, image_id: int) -> Optional[Image]:
        """Get image by ID."""
        return db.query(Image).filter(Image.id == image_id).first()


class EvaluationRepository:
    """Repository for evaluation operations."""

    @staticmethod
    def create(
        db: Session,
        image_id: int,
        campaign_id: int,
        pctr: float,
        reasoning: str,
        is_best: bool = False
    ) -> Evaluation:
        """Create an evaluation record."""
        evaluation = Evaluation(
            image_id=image_id,
            campaign_id=campaign_id,
            pctr=pctr,
            reasoning=reasoning,
            is_best=is_best
        )
        db.add(evaluation)
        db.commit()
        db.refresh(evaluation)
        logger.info("Evaluation created", evaluation_id=evaluation.id, pctr=pctr, is_best=is_best)
        return evaluation

    @staticmethod
    def get_by_campaign(db: Session, campaign_id: int) -> List[Evaluation]:
        """Get all evaluations for a campaign."""
        return db.query(Evaluation).filter(Evaluation.campaign_id == campaign_id).all()

    @staticmethod
    def mark_best(db: Session, campaign_id: int, evaluation_id: int) -> None:
        """Mark an evaluation as the best for a campaign."""
        # Unmark all previous best evaluations
        db.query(Evaluation).filter(
            Evaluation.campaign_id == campaign_id,
            Evaluation.is_best == True
        ).update({"is_best": False})
        
        # Mark new best
        evaluation = db.query(Evaluation).filter(Evaluation.id == evaluation_id).first()
        if evaluation:
            evaluation.is_best = True
            db.commit()
            logger.info("Best evaluation marked", campaign_id=campaign_id, evaluation_id=evaluation_id)

    @staticmethod
    def get_best(db: Session, campaign_id: int) -> Optional[Evaluation]:
        """Get the best evaluation for a campaign."""
        return db.query(Evaluation).filter(
            Evaluation.campaign_id == campaign_id,
            Evaluation.is_best == True
        ).first()




