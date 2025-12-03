#!/bin/bash
# Initialize Ollama models on first startup

echo "Waiting for Ollama to be ready..."
sleep 10

echo "Pulling Mistral model..."
docker exec creativa-ollama ollama pull mistral:7b-instruct-q4_K_M

echo "Pulling LLaVA model..."
docker exec creativa-ollama ollama pull llava:7b-v1.6-mistral-q4_K_M

echo "Models initialized successfully!"




