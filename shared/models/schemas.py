"""Pydantic schemas for data structures."""

from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class Brief(BaseModel):
    """Creative brief input."""
    text: str = Field(..., description="Brief text describing the creative goal")
    topic: Optional[str] = Field(None, description="Optional topic or theme")


class Prompt(BaseModel):
    """Generated prompt for image generation."""
    text: str = Field(..., description="Prompt text")
    order: int = Field(..., description="Prompt order/index")


class ImageData(BaseModel):
    """Generated image data."""
    file_path: str = Field(..., description="Path to image file")
    prompt: str = Field(..., description="Prompt used for generation")
    prompt_order: int = Field(..., description="Original prompt order")
    created_at: datetime = Field(default_factory=datetime.now)


class Evaluation(BaseModel):
    """Evaluation result for a creative."""
    image_id: Optional[int] = None
    image_path: str = Field(..., description="Path to evaluated image")
    prompt: str = Field(..., description="Prompt used for generation")
    pctr: float = Field(..., ge=0.0, le=1.0, description="Predicted CTR score")
    reasoning: str = Field(..., description="Evaluation reasoning")
    is_best: bool = Field(default=False, description="Whether this is the best creative")


class Creative(BaseModel):
    """Complete creative with evaluation."""
    id: Optional[int] = None
    brief: str
    prompts: List[Prompt]
    images: List[ImageData]
    evaluations: List[Evaluation]
    best_creative: Optional[Evaluation] = None
    status: str = Field(default="pending", description="Generation status")
    created_at: datetime = Field(default_factory=datetime.now)


class CreativeState(BaseModel):
    """State for LangGraph workflow."""
    brief: str
    prompts: List[str] = Field(default_factory=list)
    images: List[ImageData] = Field(default_factory=list)
    evaluations: List[Evaluation] = Field(default_factory=list)
    best_creative: Optional[Evaluation] = None
    status: str = "pending"
    campaign_id: Optional[int] = None


class GenerateRequest(BaseModel):
    """API request for creative generation."""
    brief: str = Field(..., description="Creative brief")
    topic: Optional[str] = Field(None, description="Optional topic")


class GenerateResponse(BaseModel):
    """API response for creative generation."""
    campaign_id: int
    status: str
    message: str


class CreativeResponse(BaseModel):
    """API response with creative data."""
    id: int
    brief: str
    status: str
    prompts: List[Prompt]
    images: List[ImageData]
    evaluations: List[Evaluation]
    best_creative: Optional[Evaluation]
    created_at: datetime




