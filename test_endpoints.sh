#!/usr/bin/env bash

echo "🧪 Testing the updated /tools endpoint..."

# Test /server-info first
echo "1. Testing /server-info endpoint:"
curl -s https://fastapi-mcp-bridge-production.up.railway.app/server-info | python3 -m json.tool
echo ""

# Test /tools endpoint  
echo "2. Testing /tools endpoint:"
curl -s https://fastapi-mcp-bridge-production.up.railway.app/tools | python3 -m json.tool
echo ""

echo "3. Testing with verbose output:"
curl -v https://fastapi-mcp-bridge-production.up.railway.app/tools 2>&1 | grep -E "(HTTP|detail)"
