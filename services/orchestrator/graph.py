"""LangGraph workflow definition."""

from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
import structlog

from services.orchestrator.nodes.concept_node import concept_node
from services.orchestrator.nodes.generation_node import generation_node
from services.orchestrator.nodes.evaluation_node import evaluation_node
from services.orchestrator.nodes.finalize_node import finalize_node
from shared.models.schemas import ImageData, Evaluation

logger = structlog.get_logger(__name__)


class CreativeState(TypedDict):
    """State for LangGraph workflow."""
    brief: str
    prompts: List[str]
    images: List[dict]  # ImageData as dict
    evaluations: List[dict]  # Evaluation as dict
    best_creative: Optional[dict]  # Evaluation as dict
    status: str
    campaign_id: Optional[int]


def create_workflow() -> StateGraph:
    """Create LangGraph workflow."""
    logger.info("Creating LangGraph workflow")
    
    # Create graph
    workflow = StateGraph(CreativeState)
    
    # Add nodes
    workflow.add_node("concept", concept_node)
    workflow.add_node("generation", generation_node)
    workflow.add_node("evaluation", evaluation_node)
    workflow.add_node("finalize", finalize_node)
    
    # Define edges
    workflow.set_entry_point("concept")
    workflow.add_edge("concept", "generation")
    workflow.add_edge("generation", "evaluation")
    workflow.add_edge("evaluation", "finalize")
    workflow.add_edge("finalize", END)
    
    # Future: conditional edge for iteration
    # workflow.add_conditional_edges(
    #     "evaluation",
    #     should_retry,
    #     {
    #         "retry": "concept",
    #         "continue": "finalize"
    #     }
    # )
    
    # Compile graph
    app = workflow.compile()
    
    logger.info("Workflow created successfully")
    return app




