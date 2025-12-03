"""Main orchestrator service entry point."""

import asyncio
import structlog
from pathlib import Path

from shared.config import get_config
from shared.database.session import init_db
from services.orchestrator.graph import create_workflow

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.make_filtering_bound_logger(
        get_config().settings.log_level
    ),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


async def main():
    """Main orchestrator service."""
    logger.info("Starting Creativa Orchestrator")
    
    # Initialize database
    init_db()
    
    # Create workflow
    workflow = create_workflow()
    
    logger.info("Orchestrator ready", workflow_nodes=["concept", "generation", "evaluation", "finalize"])
    
    # Keep service running
    # In production, this would be called by API service
    while True:
        await asyncio.sleep(60)
        logger.debug("Orchestrator heartbeat")


if __name__ == "__main__":
    asyncio.run(main())




