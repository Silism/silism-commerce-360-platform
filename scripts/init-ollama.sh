#!/bin/bash

# Script to initialize Ollama with Mistral model
# This script should be run after Ollama container is up

set -e

echo "🤖 Initializing Ollama with Mistral model..."
echo "================================================"

# Wait for Ollama to be ready
echo "⏳ Waiting for Ollama service to be ready..."
max_attempts=30
attempt=0

while [ $attempt -lt $max_attempts ]; do
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "✅ Ollama service is ready!"
        break
    fi
    
    attempt=$((attempt + 1))
    echo "   Attempt $attempt/$max_attempts - waiting..."
    sleep 2
done

if [ $attempt -eq $max_attempts ]; then
    echo "❌ Ollama service failed to start after $max_attempts attempts"
    exit 1
fi

# Check if Mistral model is already pulled
echo ""
echo "🔍 Checking if Mistral model is already available..."
if curl -s http://localhost:11434/api/tags | grep -q "mistral"; then
    echo "✅ Mistral model is already available!"
else
    echo "📥 Pulling Mistral model (this may take a few minutes)..."
    echo "   Model size: ~4.1GB"
    echo ""
    
    # Pull the model
    docker exec silism-ollama ollama pull mistral
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ Mistral model pulled successfully!"
    else
        echo ""
        echo "❌ Failed to pull Mistral model"
        exit 1
    fi
fi

# Test the model
echo ""
echo "🧪 Testing Mistral model..."
test_response=$(curl -s http://localhost:11434/api/generate -d '{
  "model": "mistral",
  "prompt": "Say hello in one word",
  "stream": false
}')

if echo "$test_response" | grep -q "response"; then
    echo "✅ Mistral model is working correctly!"
    echo ""
    echo "================================================"
    echo "🎉 Ollama initialization complete!"
    echo ""
    echo "You can now use the AI Copilot in Streamlit:"
    echo "  → http://localhost:8501"
    echo ""
    echo "Available AI features:"
    echo "  • Natural language to SQL generation"
    echo "  • Automatic query execution"
    echo "  • AI-powered business insights"
    echo "  • Data analysis and recommendations"
    echo "================================================"
else
    echo "⚠️ Mistral model test failed"
    echo "Response: $test_response"
    exit 1
fi
