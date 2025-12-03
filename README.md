# Creativa Assistant MVP

Open source multi-step creative generation and evaluation pipeline using LangGraph, Ollama, and HuggingFace.

## Architecture

- **Orchestrator**: LangGraph-based workflow supervisor
- **API**: FastAPI REST API server
- **Web UI**: Gradio interface
- **LLM/VLM**: Ollama (Mistral 7B, LLaVA 7B) - runs locally
- **Image Generation**: HuggingFace Inference API (SDXL) - hosted open source

## Quick Start

### Prerequisites

- Docker Desktop (Windows/Mac) or Docker + Docker Compose (Linux)
- HuggingFace account with API token (free tier available)
- 16GB+ RAM recommended

> **First launch takes 20-30 minutes:**
> - 5-10 min: Docker image build
> - 10-15 min: Ollama models download (~8GB)
> - 5-10 min: First creative generation

### First Launch

#### Step 1: Get HuggingFace API Token

1. Register at [HuggingFace](https://huggingface.co/join)
2. Go to [Settings → Access Tokens](https://huggingface.co/settings/tokens)
3. Create new token with `read` permissions
4. Copy the token

#### Step 2: Create `.env` File

Create `.env` file in project root:

```bash
OLLAMA_BASE_URL=http://ollama:11434
HUGGINGFACE_API_KEY=hf_your_token_here
DATABASE_URL=sqlite:///./data/creativa.db
LOG_LEVEL=INFO
LOG_FORMAT=json
NUM_PROMPTS=5
IMAGE_WIDTH=1024
IMAGE_HEIGHT=1024
```

**Important:** Replace `hf_your_token_here` with your actual token.

#### Step 3: Build and Start Services

```bash
# Build Docker images
docker-compose build
# or: make build

# Start services
docker-compose up -d
# or: make up
```

Verify containers are running:
```bash
docker ps
```
You should see 4 containers: `creativa-ollama`, `creativa-orchestrator`, `creativa-api`, `creativa-web`

#### Step 4: Initialize Ollama Models

This downloads ~8GB of models (takes 10-15 minutes):

```bash
docker exec creativa-ollama ollama pull mistral:7b-instruct-q4_K_M
docker exec creativa-ollama ollama pull llava:7b-v1.6-mistral-q4_K_M
# or: make init-models
```

#### Step 5: Verify Setup

1. **Check API**: http://localhost:8000/docs (Swagger UI)
2. **Check Web UI**: http://localhost:7860
3. **Check health**: `curl http://localhost:8000/api/v1/health`

#### Step 6: Generate First Creative

1. Open http://localhost:7860
2. Enter brief (e.g., "A modern tech startup logo with blue and white colors")
3. Click "Generate Creative"
4. Wait 5-10 minutes for completion

### Daily Usage

```bash
# Start services
make up
# or: docker-compose up -d

# View logs
make logs

# Stop services
make down
```

## Usage

### Web UI

1. Open http://localhost:7860
2. Enter creative brief
3. Click "Generate Creative"
4. View results with pCTR scores and rankings

### API

```bash
# Start generation
curl -X POST http://localhost:8000/api/v1/creative/generate \
  -H "Content-Type: application/json" \
  -d '{"brief": "A futuristic cityscape at sunset"}'

# Check status
curl http://localhost:8000/api/v1/creative/1

# Get history
curl http://localhost:8000/api/v1/history
```

## Workflow

1. **Concept Node**: LLM (Ollama Mistral) generates 5 detailed prompts from brief
2. **Generation Node**: HuggingFace SDXL generates images for each prompt
3. **Evaluation Node**: VLM (Ollama LLaVA) evaluates and ranks images by pCTR
4. **Finalize Node**: Saves results to database and marks best creative

## Configuration

Edit `config/settings.yaml` to adjust:
- Number of prompts to generate
- Image dimensions
- Model parameters (temperature, max_tokens)
- Evaluation settings

## Troubleshooting

### Ollama models not loading
```bash
# Check Ollama is running
docker ps | grep ollama

# Manually pull models
docker exec creativa-ollama ollama pull mistral:7b-instruct-q4_K_M
docker exec creativa-ollama ollama pull llava:7b-v1.6-mistral-q4_K_M
```

### HuggingFace API errors
- Verify API token in `.env`
- Free tier has rate limits - wait 30 seconds between requests
- Model may be loading on first request (wait up to 2 minutes)

### Out of memory
- Reduce `NUM_PROMPTS` in `.env` to 3
- Ensure Docker has at least 10GB memory allocated
- Close other applications

### Containers not starting
- Verify Docker Desktop is running
- Check Docker has enough memory (Settings → Resources)
- Wait 1-2 minutes after `docker-compose up` for Ollama to initialize

## Project Structure

```
creativa/
├── docker-compose.yml          # Service orchestration
├── Makefile                     # Convenience commands
├── config/
│   └── settings.yaml           # Provider configurations
├── services/
│   ├── orchestrator/           # LangGraph workflow
│   ├── api/                    # FastAPI REST API
│   └── web/                    # Gradio Web UI
├── shared/
│   ├── models/                 # Pydantic schemas
│   ├── providers/              # Ollama & HuggingFace providers
│   ├── database/               # SQLAlchemy models & repositories
│   └── config.py               # Configuration management
└── data/                       # Generated images & database
```

## Future Enhancements

- Cloud provider support (OpenAI, Anthropic)
- Local GPU acceleration
- Iterative refinement loops
- Redis caching
- Celery task queues
- Prometheus monitoring
