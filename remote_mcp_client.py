from typing import Optional, Literal
from contextlib import AsyncExitStack
import traceback

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from datetime import datetime
from utils.logger import logger
import json
import os

from anthropic import Anthropic
from anthropic.types import Message


class RemoteMCPClient:
    def __init__(self):
        # Initialize session and client objects
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.llm = Anthropic()
        self.tools = []
        self.messages = []
        self.logger = logger
        self.transport_type: Optional[str] = None

    async def connect_to_server(
        self, 
        server_url_or_path: str, 
        transport: Literal["stdio", "streamable_http", "sse"] = "stdio",
        bearer_token: str = "",
        custom_headers: Optional[dict] = None
    ):
        """Connect to MCP server via different transports"""
        try:
            self.transport_type = transport
            
            if transport == "stdio":
                # Local stdio server (existing functionality)
                await self._connect_stdio(server_url_or_path)
            elif transport == "streamable_http":
                # Remote HTTP server
                await self._connect_streamable_http(server_url_or_path, bearer_token, custom_headers)
            elif transport == "sse":
                # Remote SSE server  
                await self._connect_sse(server_url_or_path, custom_headers)
            else:
                raise ValueError(f"Unsupported transport: {transport}")

            await self.session.initialize()
            self.logger.info(f"Connected to MCP server via {transport}")

            mcp_tools = await self.get_mcp_tools()
            
            # Safely process tools for internal storage
            self.tools = []
            for tool in mcp_tools:
                try:
                    tool_dict = {
                        "name": str(tool.name) if hasattr(tool, 'name') and tool.name else "unknown",
                        "description": str(tool.description) if hasattr(tool, 'description') and tool.description else "",
                    }
                    
                    # Handle inputSchema safely for Anthropic API
                    if hasattr(tool, 'inputSchema') and tool.inputSchema is not None:
                        try:
                            if hasattr(tool.inputSchema, 'model_dump'):
                                tool_dict["input_schema"] = tool.inputSchema.model_dump()
                            elif hasattr(tool.inputSchema, 'dict'):
                                tool_dict["input_schema"] = tool.inputSchema.dict()
                            elif isinstance(tool.inputSchema, dict):
                                tool_dict["input_schema"] = tool.inputSchema
                            else:
                                # For Anthropic API, we need a proper schema
                                tool_dict["input_schema"] = {"type": "object", "properties": {}}
                        except Exception:
                            tool_dict["input_schema"] = {"type": "object", "properties": {}}
                    else:
                        tool_dict["input_schema"] = {"type": "object", "properties": {}}
                    
                    self.tools.append(tool_dict)
                    
                except Exception as e:
                    self.logger.error(f"Error processing tool during connection: {e}")
                    # Continue with other tools

            self.logger.info(
                f"Available tools: {[tool['name'] for tool in self.tools]}"
            )

            return True

        except Exception as e:
            self.logger.error(f"Error connecting to MCP server: {e}")
            
            # Provide helpful error messages for common issues
            if "401" in str(e) or "Unauthorized" in str(e):
                self.logger.error("Authentication failed. Please check your Bearer token.")
                self.logger.error("Set the BEARER_TOKEN environment variable or pass bearer_token parameter.")
            elif "404" in str(e) or "Not Found" in str(e):
                self.logger.error("Server endpoint not found. Please check the server URL.")
            elif "Connection" in str(e) or "timeout" in str(e).lower():
                self.logger.error("Connection failed. Please check if the server is running and accessible.")
            
            traceback.print_exc()
            raise

    async def _connect_stdio(self, server_script_path: str):
        """Connect to local stdio server"""
        is_python = server_script_path.endswith(".py")
        is_js = server_script_path.endswith(".js")
        if not (is_python or is_js):
            raise ValueError("Server script must be a .py or .js file")

        command = "python" if is_python else "node"
        server_params = StdioServerParameters(
            command=command, args=[server_script_path], env=None
        )

        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        self.stdio, self.write = stdio_transport
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(self.stdio, self.write)
        )

    async def _connect_streamable_http(self, server_url: str, bearer_token: str = "", custom_headers: Optional[dict] = None):
        """Connect to remote streamable HTTP server"""
        if not server_url.startswith(("http://", "https://")):
            server_url = f"http://{server_url}"
        
        # Ensure URL ends with /mcp path if not present
        if not server_url.endswith("/mcp"):
            server_url = f"{server_url}/mcp"
            
        try:
            from mcp.client.streamable_http import streamablehttp_client
            
            # Create headers for authentication if token is provided
            headers = {}
            if bearer_token:
                headers["Authorization"] = f"Bearer {bearer_token}"
            
            # Add custom headers if provided (for user credentials)
            if custom_headers:
                headers.update(custom_headers)
                
            http_transport = await self.exit_stack.enter_async_context(
                streamablehttp_client(server_url, headers=headers)
            )
            read_stream, write_stream, _ = http_transport
            self.session = await self.exit_stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )
        except ImportError:
            raise NotImplementedError("Streamable HTTP transport not available in this MCP SDK version.")

    async def _connect_sse(self, server_url: str, custom_headers: Optional[dict] = None):
        """Connect to remote SSE server"""
        try:
            from mcp.client.sse import sse_client

            # Use the URL as provided - don't modify it
            # For ClickUp MCP, we need to append /sse to the base URL
            if not server_url.endswith('/sse'):
                server_url = f"{server_url}/sse"
            
            self.logger.info(f"Connecting to SSE endpoint: {server_url}")
            
            # Store custom headers for later use in requests
            self.custom_headers = custom_headers or {}
            
            sse_transport = await self.exit_stack.enter_async_context(
                sse_client(server_url)
            )
            read_stream, write_stream = sse_transport
            self.session = await self.exit_stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )
        except ImportError:
            raise NotImplementedError("SSE transport not available in this MCP SDK version. Use 'streamable_http' instead.")

    # Rest of the methods remain the same...
    async def get_mcp_tools(self):
        try:
            self.logger.info("Requesting tools from MCP server...")
            response = await self.session.list_tools()
            self.logger.info(f"Received response: {type(response)}")
            
            if response is None:
                self.logger.error("Response is None")
                raise ValueError("MCP server returned None response")
            
            if not hasattr(response, 'tools'):
                self.logger.error(f"Response has no 'tools' attribute. Available attributes: {dir(response)}")
                raise ValueError("MCP server response missing 'tools' attribute")
            
            tools = response.tools
            if tools is None:
                self.logger.error("Tools list is None")
                raise ValueError("MCP server returned None tools list")
            
            self.logger.info(f"Found {len(tools)} tools")
            return tools
            
        except Exception as e:
            self.logger.error(f"Error getting MCP tools: {str(e)}")
            self.logger.error(f"Exception type: {type(e)}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            raise

    async def process_query(self, query: str):
        try:
            self.logger.info(f"Processing query: {query}")
            user_message = {"role": "user", "content": query}
            self.messages = [user_message]

            while True:
                response = await self.call_llm()

                # the response is a text message
                if response.content[0].type == "text" and len(response.content) == 1:
                    assistant_message = {
                        "role": "assistant",
                        "content": response.content[0].text,
                    }
                    self.messages.append(assistant_message)
                    await self.log_conversation()
                    break

                # the response is a tool call
                assistant_message = {
                    "role": "assistant",
                    "content": response.to_dict()["content"],
                }
                self.messages.append(assistant_message)
                await self.log_conversation()

                for content in response.content:
                    if content.type == "tool_use":
                        tool_name = content.name
                        tool_args = content.input
                        tool_use_id = content.id
                        self.logger.info(
                            f"Calling tool {tool_name} with args {tool_args}"
                        )
                        try:
                            result = await self.session.call_tool(tool_name, tool_args)
                            self.logger.info(f"Tool {tool_name} result: {result}...")
                            self.messages.append(
                                {
                                    "role": "user",
                                    "content": [
                                        {
                                            "type": "tool_result",
                                            "tool_use_id": tool_use_id,
                                            "content": result.content,
                                        }
                                    ],
                                }
                            )
                            await self.log_conversation()
                        except Exception as e:
                            self.logger.error(f"Error calling tool {tool_name}: {e}")
                            raise

            return self.messages

        except Exception as e:
            self.logger.error(f"Error processing query: {e}")
            raise

    async def call_llm(self):
        try:
            self.logger.info("Calling LLM")
            return self.llm.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=1000,
                messages=self.messages,
                tools=self.tools,
            )
        except Exception as e:
            self.logger.error(f"Error calling LLM: {e}")
            raise

    async def cleanup(self):
        try:
            await self.exit_stack.aclose()
            self.logger.info("Disconnected from MCP server")
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
            traceback.print_exc()
            raise

    async def log_conversation(self):
        os.makedirs("conversations", exist_ok=True)

        serializable_conversation = []

        for message in self.messages:
            try:
                serializable_message = {"role": message["role"], "content": []}

                # Handle both string and list content
                if isinstance(message["content"], str):
                    serializable_message["content"] = message["content"]
                elif isinstance(message["content"], list):
                    for content_item in message["content"]:
                        if hasattr(content_item, "to_dict"):
                            serializable_message["content"].append(
                                content_item.to_dict()
                            )
                        elif hasattr(content_item, "dict"):
                            serializable_message["content"].append(content_item.dict())
                        elif hasattr(content_item, "model_dump"):
                            serializable_message["content"].append(
                                content_item.model_dump()
                            )
                        else:
                            serializable_message["content"].append(content_item)

                serializable_conversation.append(serializable_message)
            except Exception as e:
                self.logger.error(f"Error processing message: {str(e)}")
                self.logger.debug(f"Message content: {message}")
                raise

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filepath = os.path.join("conversations", f"conversation_{timestamp}.json")

        try:
            with open(filepath, "w") as f:
                json.dump(serializable_conversation, f, indent=2, default=str)
        except Exception as e:
            self.logger.error(f"Error writing conversation to file: {str(e)}")
            self.logger.debug(f"Serializable conversation: {serializable_conversation}")
            raise
