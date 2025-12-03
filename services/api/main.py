"""FastAPI main application."""

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, BackgroundTasks, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
import structlog

from shared.config import get_config
from shared.database.session import init_db, get_db_session
from shared.database.repositories import (
    CampaignRepository,
    PromptRepository,
    ImageRepository,
    EvaluationRepository
)
from shared.models.schemas import (
    GenerateRequest,
    GenerateResponse,
    CreativeResponse,
    Prompt,
    ImageData,
    Evaluation
)
from services.orchestrator.graph import create_workflow

# Configure structured logging
config = get_config()
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.make_filtering_bound_logger(config.settings.log_level),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)

# Global workflow instance
workflow = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global workflow
    
    # Startup
    logger.info("Starting Creativa API")
    init_db()
    workflow = create_workflow()
    logger.info("API ready")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Creativa API")


app = FastAPI(
    title="Creativa Assistant API",
    description="Multi-step creative generation and evaluation API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def run_workflow(campaign_id: int, brief: str):
    """Run LangGraph workflow in background."""
    logger.info("Starting workflow", campaign_id=campaign_id)
    
    try:
        # Initial state
        initial_state = {
            "brief": brief,
            "prompts": [],
            "images": [],
            "evaluations": [],
            "best_creative": None,
            "status": "running",
            "campaign_id": campaign_id
        }
        
        # Run workflow
        result = await workflow.ainvoke(initial_state)
        
        logger.info("Workflow completed", campaign_id=campaign_id, status=result.get("status"))
    
    except Exception as e:
        logger.error("Workflow failed", campaign_id=campaign_id, error=str(e))
        db_gen = get_db_session()
        db = next(db_gen)
        try:
            CampaignRepository.update_status(db, campaign_id, "failed")
        finally:
            db.close()


@app.post("/api/v1/creative/generate", response_model=GenerateResponse)
async def generate_creative(
    request: GenerateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session)
):
    """Start creative generation workflow."""
    logger.info("Received generation request", brief_length=len(request.brief))
    
    # Create campaign
    campaign = CampaignRepository.create(db, request.brief, status="pending")
    
    # Start workflow in background
    background_tasks.add_task(run_workflow, campaign.id, request.brief)
    
    return GenerateResponse(
        campaign_id=campaign.id,
        status="pending",
        message="Creative generation started"
    )


@app.get("/api/v1/creative/{campaign_id}", response_model=CreativeResponse)
async def get_creative(campaign_id: int, db: Session = Depends(get_db_session)):
    """Get creative generation result."""
    campaign = CampaignRepository.get_by_id(db, campaign_id)
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Get related data
    prompts = PromptRepository.get_by_campaign(db, campaign_id)
    images = ImageRepository.get_by_campaign(db, campaign_id)
    evaluations = EvaluationRepository.get_by_campaign(db, campaign_id)
    best_eval = EvaluationRepository.get_best(db, campaign_id)
    
    # Convert to response models
    prompt_models = [Prompt(text=p.text, order=p.order) for p in prompts]
    
    image_models = []
    for img in images:
        prompt_text = next((p.text for p in prompts if p.id == img.prompt_id), "")
        image_models.append(ImageData(
            file_path=img.file_path,
            prompt=prompt_text,
            prompt_order=next((p.order for p in prompts if p.id == img.prompt_id), 0)
        ))
    
    eval_models = []
    for eval in evaluations:
        image = ImageRepository.get_by_id(db, eval.image_id)
        prompt_text = next((p.text for p in prompts if p.id == image.prompt_id), "") if image else ""
        eval_models.append(Evaluation(
            image_id=eval.image_id,
            image_path=image.file_path if image else "",
            prompt=prompt_text,
            pctr=eval.pctr,
            reasoning=eval.reasoning,
            is_best=eval.is_best
        ))
    
    best_creative = None
    if best_eval:
        image = ImageRepository.get_by_id(db, best_eval.image_id)
        prompt_text = next((p.text for p in prompts if p.id == image.prompt_id), "") if image else ""
        best_creative = Evaluation(
            image_id=best_eval.image_id,
            image_path=image.file_path if image else "",
            prompt=prompt_text,
            pctr=best_eval.pctr,
            reasoning=best_eval.reasoning,
            is_best=True
        )
    
    return CreativeResponse(
        id=campaign.id,
        brief=campaign.brief,
        status=campaign.status,
        prompts=prompt_models,
        images=image_models,
        evaluations=eval_models,
        best_creative=best_creative,
        created_at=campaign.created_at
    )


@app.get("/api/v1/creative/{campaign_id}/images/{image_id}")
async def get_image(campaign_id: int, image_id: int, db: Session = Depends(get_db_session)):
    """Get image file."""
    image = ImageRepository.get_by_id(db, image_id)
    
    if not image or image.campaign_id != campaign_id:
        raise HTTPException(status_code=404, detail="Image not found")
    
    from pathlib import Path
    image_path = Path(image.file_path)
    
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="Image file not found")
    
    return FileResponse(image_path, media_type="image/png")


@app.get("/api/v1/history")
async def get_history(limit: int = 100, db: Session = Depends(get_db_session)):
    """Get generation history."""
    campaigns = CampaignRepository.list_all(db, limit=limit)
    
    return [
        {
            "id": c.id,
            "brief": c.brief[:100] + "..." if len(c.brief) > 100 else c.brief,
            "status": c.status,
            "created_at": c.created_at.isoformat()
        }
        for c in campaigns
    ]


@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "creativa-api"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

