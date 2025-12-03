# Changelog

## [1.0.0] - MVP Release

### Added
- LangGraph-based multi-step workflow orchestration
- Ollama integration for local LLM (Mistral 7B) and VLM (LLaVA 7B)
- HuggingFace Inference API integration for image generation (SDXL)
- FastAPI REST API with async background tasks
- Gradio Web UI for interactive generation
- SQLite database with SQLAlchemy ORM
- Structured logging with structlog
- Docker Compose setup for all services
- Configuration system with YAML + environment variables
- Provider abstraction layer for future cloud integrations

### Architecture
- Microservices: orchestrator, api, web
- Shared modules: models, providers, database, config
- Open source stack: LangGraph, Ollama, HuggingFace

### Known Limitations
- Sequential image generation (HF API rate limits)
- CPU-only inference (no GPU acceleration)
- No caching or retry logic
- Basic error handling




