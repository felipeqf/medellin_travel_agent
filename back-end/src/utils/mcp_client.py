import asyncio
from contextlib import AsyncExitStack
from mcp import ClientSession
from mcp.client.sse import sse_client
from src.config.config import Config

class MCPClientManager:
    def __init__(self):
        config = Config()
        self.url = config.MCP_SERVER_URL
        self.session = None
        self.exit_stack = AsyncExitStack()
        self._lock = asyncio.Lock()

    async def get_session(self):
        async with self._lock:
            if self.session:
                return self.session
            
            try:
                # Initialize connection
                # The sse_client context manager yields (read_stream, write_stream)
                # We use exit_stack to keep the context open
                read, write = await self.exit_stack.enter_async_context(sse_client(self.url))
                self.session = await self.exit_stack.enter_async_context(ClientSession(read, write))
                await self.session.initialize()
                return self.session
            except Exception as e:
                # If connection fails, cleanup and re-raise
                await self.cleanup()
                raise e

    async def cleanup(self):
        await self.exit_stack.aclose()
        self.session = None

# Singleton instance
mcp_client = MCPClientManager()
