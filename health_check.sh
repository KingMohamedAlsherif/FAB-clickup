#!/bin/bash
# Health check script for deployment
echo "🏥 Running health check..."

# Check if the server responds to health endpoint
if curl -f -s http://localhost:${PORT:-8000}/health > /dev/null; then
    echo "✅ Health check passed"
    exit 0
else
    echo "❌ Health check failed"
    exit 1
fi
