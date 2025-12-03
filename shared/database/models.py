"""SQLAlchemy database models."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Campaign(Base):
    """Campaign table - represents a creative generation request."""
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    brief = Column(Text, nullable=False)
    status = Column(String(50), default="pending", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    prompts = relationship("Prompt", back_populates="campaign", cascade="all, delete-orphan")
    images = relationship("Image", back_populates="campaign", cascade="all, delete-orphan")
    evaluations = relationship("Evaluation", back_populates="campaign", cascade="all, delete-orphan")


class Prompt(Base):
    """Prompt table - generated prompts for a campaign."""
    __tablename__ = "prompts"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    text = Column(Text, nullable=False)
    order = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    campaign = relationship("Campaign", back_populates="prompts")
    images = relationship("Image", back_populates="prompt", cascade="all, delete-orphan")


class Image(Base):
    """Image table - generated images."""
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=False)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    file_path = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    prompt = relationship("Prompt", back_populates="images")
    campaign = relationship("Campaign", back_populates="images")
    evaluation = relationship("Evaluation", back_populates="image", uselist=False, cascade="all, delete-orphan")


class Evaluation(Base):
    """Evaluation table - evaluation results for images."""
    __tablename__ = "evaluations"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, ForeignKey("images.id"), nullable=False, unique=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    pctr = Column(Float, nullable=False)
    reasoning = Column(Text, nullable=False)
    is_best = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    image = relationship("Image", back_populates="evaluation")
    campaign = relationship("Campaign", back_populates="evaluations")




