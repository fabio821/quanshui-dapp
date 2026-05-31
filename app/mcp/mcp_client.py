"""MCP (Model Context Protocol) client — SSE connection pool with auto-reconnect."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any, Callable, Dict, List, Optional

import aiohttp
from aiohttp import ClientSession, ClientTimeout

logger = logging.getLogger("mcp_client")


class MCPConnectionError(Exception):
    """Raised when MCP server connection fails."""
    pass


class MCPToolCallError(Exception):
    """Raised when an MCP tool call fails."""
    pass


class MCPClient:
    """SSE-based MCP client with connection pooling and auto-reconnect.

    Usage:
        client = MCPClient("http://localhost:8080/sse")
        await client.connect()
        result = await client.call_tool("meituan_search_hotels", {"keyword": "北京"})
        await client.disconnect()
    """

    def __init__(
        self,
        server_url: str,
        reconnect_attempts: int = 3,
        reconnect_delay: float = 1.0,
        request_timeout: float = 30.0,
    ):
        self.server_url = server_url.rstrip("/")
        self.reconnect_attempts = reconnect_attempts
        self.reconnect_delay = reconnect_delay
        self.request_timeout = request_timeout

        self._session: Optional[ClientSession] = None
        self._connected: bool = False
        self._pending_requests: Dict[str, asyncio.Future] = {}
        self._listener_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        """Establish SSE connection to the MCP server."""
        if self._connected:
            return

        self._session = aiohttp.ClientSession(
            timeout=ClientTimeout(total=self.request_timeout)
        )

        try:
            async with self._lock:
                self._listener_task = asyncio.create_task(
                    self._sse_listener()
                )
                self._connected = True
                logger.info(f"MCP connected: {self.server_url}")
        except Exception as e:
            self._connected = False
            raise MCPConnectionError(f"Failed to connect to MCP: {e}")

    async def _sse_listener(self) -> None:
        """SSE event listener — processes incoming events."""
        if not self._session:
            return

        attempts = 0
        while attempts <= self.reconnect_attempts:
            try:
                async with self._session.get(
                    self.server_url, headers={"Accept": "text/event-stream"}
                ) as resp:
                    if resp.status != 200:
                        logger.error(
                            f"MCP SSE connection failed: {resp.status}"
                        )
                        await asyncio.sleep(self.reconnect_delay)
                        attempts += 1
                        continue

                    attempts = 0  # Reset on successful connection
                    async for line_bytes in resp.content:
                        line = line_bytes.decode("utf-8").strip()
                        if line.startswith("data: "):
                            data_str = line[6:]
                            try:
                                data = json.loads(data_str)
                                await self._handle_event(data)
                            except json.JSONDecodeError:
                                logger.warning(
                                    f"Invalid SSE data: {data_str}"
                                )

            except asyncio.CancelledError:
                logger.info("MCP listener cancelled")
                break
            except Exception as e:
                logger.error(f"MCP SSE error: {e}")
                if attempts >= self.reconnect_attempts:
                    logger.error("Max reconnect attempts reached")
                    break
                attempts += 1
                await asyncio.sleep(self.reconnect_delay * attempts)

        self._connected = False

    async def _handle_event(self, data: Dict[str, Any]) -> None:
        """Handle an incoming SSE event."""
        request_id = data.get("id")
        if request_id and request_id in self._pending_requests:
            future = self._pending_requests[request_id]
            if not future.done():
                if data.get("error"):
                    future.set_exception(
                        MCPToolCallError(data["error"].get("message", "MCP error"))
                    )
                else:
                    future.set_result(data.get("result", data))

    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Call an MCP tool and wait for the response.

        Args:
            tool_name: The tool name (e.g. "meituan_search_hotels").
            arguments: Optional parameters for the tool.

        Returns:
            The tool result.

        Raises:
            MCPConnectionError: If not connected.
            MCPToolCallError: If the tool call fails.
        """
        if not self._connected:
            raise MCPConnectionError("MCP client not connected")

        request_id = str(uuid.uuid4())
        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments or {},
            },
        }

        future: asyncio.Future = asyncio.get_event_loop().create_future()
        self._pending_requests[request_id] = future

        try:
            # Send via POST (JSON-RPC over HTTP)
            async with self._session.post(
                self.server_url.replace("/sse", "/messages"),
                json=payload,
            ) as resp:
                if resp.status != 200 and resp.status != 202:
                    error_text = await resp.text()
                    raise MCPToolCallError(
                        f"MCP call failed ({resp.status}): {error_text}"
                    )

            # Wait for SSE response
            result = await asyncio.wait_for(future, timeout=self.request_timeout)
            return result
        except asyncio.TimeoutError:
            raise MCPToolCallError(f"MCP tool call timed out: {tool_name}")
        finally:
            self._pending_requests.pop(request_id, None)

    async def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        async with self._lock:
            if self._listener_task and not self._listener_task.done():
                self._listener_task.cancel()
                try:
                    await self._listener_task
                except asyncio.CancelledError:
                    pass
                self._listener_task = None

            if self._session and not self._session.closed:
                await self._session.close()
                self._session = None

            self._connected = False
            logger.info("MCP disconnected")

    @property
    def is_connected(self) -> bool:
        return self._connected


# Singleton instance
_mcp_client: Optional[MCPClient] = None


def get_mcp_client(
    server_url: str = "http://localhost:8081/sse",
) -> MCPClient:
    """Get or create the singleton MCP client."""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient(server_url=server_url)
    return _mcp_client


async def close_mcp_client() -> None:
    """Gracefully close the singleton MCP client."""
    global _mcp_client
    if _mcp_client:
        await _mcp_client.disconnect()
        _mcp_client = None
