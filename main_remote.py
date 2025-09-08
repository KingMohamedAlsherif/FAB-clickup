from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Literal, Optional
from contextlib import asynccontextmanager
from remote_mcp_client import RemoteMCPClient
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from datetime import datetime

load_dotenv()


class Settings(BaseSettings):
    # For local stdio servers
    server_script_path: str = Field(default="/path/to/your/local/server.py", env="SERVER_SCRIPT_PATH")
    
    # For remote servers
    server_url: str = Field(default="https://clickup-mcp-1.onrender.com", env="SERVER_URL")
    transport_type: Literal["stdio", "streamable_http", "sse"] = Field(default="sse", env="TRANSPORT_TYPE")
    bearer_token: str = Field(default="", env="AUTH_TOKEN")
    
    # Anthropic API key for Claude AI
    anthropic_api_key: str = Field(default="", env="ANTHROPIC_API_KEY")
    
    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = RemoteMCPClient()
    try:
        # Validate configuration
        # For ClickUp MCP with header-based auth, we don't need bearer token validation
        # if settings.transport_type in ["streamable_http", "sse"] and not settings.bearer_token:
        #     raise ValueError("Bearer token is required for remote HTTP/SSE connections")
        
        if settings.transport_type == "stdio":
            # Connect to local server
            connected = await client.connect_to_server(
                settings.server_script_path, 
                transport="stdio"
            )
        else:
            # Connect to remote server
            print(f"Connecting to: {settings.server_url}")
            print(f"Transport: {settings.transport_type}")
            print(f"Bearer token provided: {'Yes' if settings.bearer_token else 'No'}")
            
            connected = await client.connect_to_server(
                settings.server_url, 
                transport=settings.transport_type,
                bearer_token=settings.bearer_token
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


@app.post("/query-with-auth")
async def process_query_with_auth(
    request: QueryRequest,
    clickup_api_key: str = Header(..., alias="X-ClickUp-API-Key"),
    clickup_team_id: str = Header(..., alias="X-ClickUp-Team-ID")
):
    """Process a query with user-specific ClickUp credentials"""
    try:
        # Create a temporary client with user's credentials
        temp_client = RemoteMCPClient()
        
        # Connect to ClickUp MCP server with user credentials
        connected = await temp_client.connect_to_server(
            settings.server_url,
            transport=settings.transport_type,
            bearer_token=settings.bearer_token,
            custom_headers={
                "X-ClickUp-API-Key": clickup_api_key,
                "X-ClickUp-Team-ID": clickup_team_id
            }
        )
        
        if not connected:
            raise HTTPException(status_code=500, detail="Failed to connect to MCP server")
            
        # Process the query
        messages = await temp_client.process_query(request.query)
        
        # Clean up the temporary client
        await temp_client.cleanup()
        
        return {"messages": messages}
        
    except Exception as e:
        # Ensure cleanup even on error
        try:
            await temp_client.cleanup()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tools")
async def get_tools():
    """Get the list of available tools"""
    try:
        tools = await app.state.client.get_mcp_tools()
        
        # Safely serialize tools
        serialized_tools = []
        for tool in tools:
            try:
                # Convert tool to dictionary safely
                tool_dict = {
                    "name": str(tool.name) if hasattr(tool, 'name') and tool.name else "unknown",
                    "description": str(tool.description) if hasattr(tool, 'description') and tool.description else "",
                }
                
                # Handle inputSchema safely
                if hasattr(tool, 'inputSchema') and tool.inputSchema is not None:
                    try:
                        # Try different serialization methods
                        if hasattr(tool.inputSchema, 'model_dump'):
                            tool_dict["input_schema"] = tool.inputSchema.model_dump()
                        elif hasattr(tool.inputSchema, 'dict'):
                            tool_dict["input_schema"] = tool.inputSchema.dict()
                        elif isinstance(tool.inputSchema, dict):
                            tool_dict["input_schema"] = tool.inputSchema
                        else:
                            # Convert to string as fallback
                            tool_dict["input_schema"] = str(tool.inputSchema)
                    except Exception as schema_error:
                        print(f"Schema serialization error for {tool.name}: {schema_error}")
                        tool_dict["input_schema"] = {"error": f"Failed to serialize: {str(schema_error)}"}
                else:
                    tool_dict["input_schema"] = {}
                    
                serialized_tools.append(tool_dict)
                
            except Exception as tool_error:
                print(f"Tool serialization error: {tool_error}")
                serialized_tools.append({
                    "name": "error",
                    "description": f"Failed to serialize tool: {str(tool_error)}",
                    "input_schema": {}
                })
        
        return {"tools": serialized_tools}
        
    except Exception as e:
        import traceback
        error_msg = f"Error retrieving tools: {str(e)}"
        print(f"Tools endpoint error: {error_msg}")
        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=error_msg)


@app.get("/tools-with-auth")
async def get_tools_with_auth(
    clickup_api_key: str = Header(..., alias="X-ClickUp-API-Key"),
    clickup_team_id: str = Header(..., alias="X-ClickUp-Team-ID")
):
    """Get tools with user-specific ClickUp credentials"""
    try:
        # Create a temporary client with user's credentials
        temp_client = RemoteMCPClient()
        
        # Connect to ClickUp MCP server with user credentials
        connected = await temp_client.connect_to_server(
            settings.server_url,
            transport=settings.transport_type,
            bearer_token=settings.bearer_token,
            custom_headers={
                "X-ClickUp-API-Key": clickup_api_key,
                "X-ClickUp-Team-ID": clickup_team_id
            }
        )
        
        if not connected:
            raise HTTPException(status_code=500, detail="Failed to connect to MCP server")
            
        # Get tools
        tools = await temp_client.get_mcp_tools()
        
        # Safely serialize tools
        serialized_tools = []
        for tool in tools:
            try:
                tool_dict = {
                    "name": str(tool.name) if hasattr(tool, 'name') and tool.name else "unknown",
                    "description": str(tool.description) if hasattr(tool, 'description') and tool.description else "",
                }
                
                if hasattr(tool, 'inputSchema') and tool.inputSchema is not None:
                    try:
                        if hasattr(tool.inputSchema, 'model_dump'):
                            tool_dict["input_schema"] = tool.inputSchema.model_dump()
                        elif hasattr(tool.inputSchema, 'dict'):
                            tool_dict["input_schema"] = tool.inputSchema.dict()
                        elif isinstance(tool.inputSchema, dict):
                            tool_dict["input_schema"] = tool.inputSchema
                        else:
                            tool_dict["input_schema"] = str(tool.inputSchema)
                    except Exception as schema_error:
                        tool_dict["input_schema"] = {"error": f"Failed to serialize: {str(schema_error)}"}
                else:
                    tool_dict["input_schema"] = {}
                    
                serialized_tools.append(tool_dict)
                
            except Exception as tool_error:
                serialized_tools.append({
                    "name": "error",
                    "description": f"Failed to serialize tool: {str(tool_error)}",
                    "input_schema": {}
                })
        
        # Clean up the temporary client
        await temp_client.cleanup()
        
        return {"tools": serialized_tools}
        
    except Exception as e:
        # Ensure cleanup even on error
        try:
            await temp_client.cleanup()
        except:
            pass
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


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "MCP Client API"
    }


if __name__ == "__main__":
    import uvicorn
    import os
    
    # Use PORT environment variable for deployment platforms like Render
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)