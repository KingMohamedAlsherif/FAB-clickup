from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Literal
from contextlib import asynccontextmanager
from remote_mcp_client import RemoteMCPClient
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    # For local stdio servers
    server_script_path: str = "/path/to/your/local/server.py"
    
    # For remote servers
    server_url: str = "https://czlonkowskin8n-mcp-railwaylatest-production-4a30.up.railway.app/mcp"
    transport_type: Literal["stdio", "streamable_http", "sse"] = "sse"


settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = RemoteMCPClient()
    try:
        if settings.transport_type == "stdio":
            # Connect to local server
            connected = await client.connect_to_server(
                settings.server_script_path, 
                transport="stdio"
            )
        else:
            # Connect to remote server
            connected = await client.connect_to_server(
                settings.server_url, 
                transport=settings.transport_type
            )
            
        if not connected:
            raise HTTPException(
                status_code=500, detail="Failed to connect to MCP server"
            )
        app.state.client = client
        yield
    except Exception as e:
        print(f"Error during lifespan: {e}")
        raise HTTPException(status_code=500, detail="Error during lifespan") from e
    finally:
        # shutdown
        await client.cleanup()


app = FastAPI(title="MCP Client API", lifespan=lifespan)


# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)


class QueryRequest(BaseModel):
    query: str


class Message(BaseModel):
    role: str
    content: Any


class ToolCall(BaseModel):
    name: str
    args: Dict[str, Any]


@app.post("/query")
async def process_query(request: QueryRequest):
    """Process a query and return the response"""
    try:
        messages = await app.state.client.process_query(request.query)
        return {"messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tools")
async def get_tools():
    """Get the list of available tools"""
    try:
        tools = await app.state.client.get_mcp_tools()
        return {
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.inputSchema,
                }
                for tool in tools
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/server-info")
async def get_server_info():
    """Get information about the connected server"""
    try:
        client = app.state.client
        return {
            "transport_type": client.transport_type,
            "connected": client.session is not None,
            "tools_count": len(client.tools)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)