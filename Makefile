.PHONY: help build up down logs init-models clean

help:
	@echo "Creativa Assistant - Makefile commands:"
	@echo "  make build      - Build Docker images"
	@echo "  make up         - Start all services"
	@echo "  make down       - Stop all services"
	@echo "  make logs       - Show logs"
	@echo "  make init-models - Initialize Ollama models"
	@echo "  make clean      - Clean up data and volumes"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

init-models:
	@echo "Initializing Ollama models..."
	docker exec creativa-ollama ollama pull mistral:7b-instruct-q4_K_M
	docker exec creativa-ollama ollama pull llava:7b-v1.6-mistral-q4_K_M
	@echo "Models initialized!"

clean:
	docker-compose down -v
	rm -rf data/




