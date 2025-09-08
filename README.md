# FastAPI MCP Bridge

A FastAPI service that provides REST endpoints to interact with Model Context Protocol (MCP) servers. This API enables AI agents to access MCP tools through simple HTTP requests.

## 🚀 **DEPLOYMENT READY FOR RENDER!**

This bridge is fully configured and ready for deployment on Render hosting platform. See `RENDER_DEPLOYMENT_SUMMARY.md` for quick deployment steps.

## 🚀 Features

- **Connect to remote MCP servers** via SSE, HTTP, or local stdio
- **AI-powered query processing** using Claude AI
- **Tool discovery and execution** through REST endpoints
- **Conversation logging** and management
- **CORS enabled** for web integration
- **OpenAPI specification** for easy integration

## 🏗️ Architecture

```
Your Website/Agent  →  FastAPI Bridge  →  MCP Server (context7)
     (HTTP/REST)         (this repo)        (MCP Protocol)
```

This bridge allows any application to access MCP tools without implementing the MCP protocol directly.

## 🔧 Endpoints

### `POST /query`
Send natural language queries to the AI agent. The agent will:
1. Analyze the query using Claude AI
2. Determine if MCP tools are needed
3. Execute relevant tool calls automatically
4. Return a complete conversational response

**Example:**
```bash
curl -X POST http://your-api.com/query \
  -H "Content-Type: application/json" \
  -d '{"query": "How do I implement authentication in Next.js?"}'
```

### `GET /tools`
Retrieve all available MCP tools from the connected server.

**Example:**
```bash
curl http://your-api.com/tools
```

### `GET /server-info`
Get information about the current MCP server connection status.

**Example:**
```bash
curl http://your-api.com/server-info
```

## 🌐 Integration Examples

### JavaScript/Frontend
```javascript
const API_BASE = 'https://your-deployed-api.com';

// Get available tools
async function getTools() {
    const response = await fetch(`${API_BASE}/tools`);
    return response.json();
}

// Send AI query
async function askAI(question) {
    const response = await fetch(`${API_BASE}/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: question })
    });
    return response.json();
}

// Usage
askAI("How do I use React hooks?")
    .then(result => console.log(result.messages));
```

### Python Backend
```python
import requests

API_BASE = "https://your-deployed-api.com"

def get_ai_response(question):
    response = requests.post(f"{API_BASE}/query", 
        json={"query": question})
    return response.json()

# Usage
result = get_ai_response("How do I implement authentication in Next.js?")
print(result["messages"])
```

## 🚂 Deploy to Railway

1. **Fork this repository** or clone it to your GitHub account
2. **Go to [Railway](https://railway.app/dashboard)**
3. **Click "New Project" → "Deploy from GitHub repo"**
4. **Select this repository**
5. **Set environment variables:**
   - `ANTHROPIC_API_KEY` = your-anthropic-api-key
   - `SERVER_URL` = https://mcp.context7.com/sse
   - `TRANSPORT_TYPE` = sse
6. **Deploy!**

Your API will be available at: `https://your-app-name.up.railway.app`

## 🔑 Environment Variables

- `ANTHROPIC_API_KEY`: Your Anthropic API key for Claude AI
- `SERVER_URL`: MCP server URL (default: https://mcp.context7.com/sse)
- `TRANSPORT_TYPE`: Connection type (default: sse)

## 📋 Requirements

The application automatically installs these dependencies:
- FastAPI
- Uvicorn
- Anthropic
- MCP Python SDK
- Pydantic Settings
- Python-dotenv

## 🛠️ Local Development

```bash
# Clone the repository
git clone https://github.com/Ahmedalshafy/fastapi-mcp-bridge.git
cd fastapi-mcp-bridge

# Install dependencies
pip install fastapi uvicorn anthropic mcp python-dotenv pydantic-settings

# Set environment variables
export ANTHROPIC_API_KEY=your-key-here
export SERVER_URL=https://mcp.context7.com/sse
export TRANSPORT_TYPE=sse

# Run the application
uvicorn main_remote:app --reload --port 8080
```

Visit `http://localhost:8080/docs` for the interactive API documentation.

## 📖 OpenAPI Documentation

The API includes a complete OpenAPI 3.0.3 specification in `openapi.yaml`. You can:

- **Generate client SDKs** for any programming language
- **View interactive docs** at `/docs` when running
- **Import into Postman** or other API tools
- **Use with code generators** like OpenAPI Generator

## 🎯 Use Cases

- **AI Agent Integration**: Add MCP capabilities to your existing AI agents
- **Documentation Service**: Access up-to-date library documentation
- **Microservice Architecture**: Separate MCP concerns from your main application
- **Research Assistant**: Build applications that can research and answer questions
- **Code Helper**: Integrate into IDEs or development tools

## 📄 License

MIT License - feel free to use this in your projects!

## 🤝 Contributing

Issues and pull requests welcome! This is a bridge to make MCP more accessible to web developers.

---

**Note**: This bridge connects to the context7 MCP server by default, which provides documentation tools for popular programming libraries. You can configure it to connect to any MCP server by changing the environment variables.