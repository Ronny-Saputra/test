import json
import base64
from typing import Any, Dict, Optional

from config.setting import env
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport


class FastMCPConfig:
    def __init__(self, server_key: Optional[str] = None):
        self.cfg = self._load_config()
        print(f"cfg: {self.cfg}")
        self.server_key = server_key or self._auto_pick_server_key()
        self.server_cfg = self.cfg[self.server_key]

        self.transport = StreamableHttpTransport(
            url=self.server_cfg["url"],
            headers=self.server_cfg.get("headers", {})
        )
        print(f"transport: {self.transport}")
        self.client = Client(self.transport)

    def _load_config(self) -> Dict[str, Any]:
        raw = getattr(env, "MCP_CONFIG", None)
        if not raw:
            raise ValueError("MCP_CONFIG missing in env")

        # base64(json)
        try:
            decoded = base64.b64decode(raw).decode("utf-8")
            return json.loads(decoded)
        except Exception:
            pass

        # plain json
        return json.loads(raw)

    def _auto_pick_server_key(self) -> str:
        if not isinstance(self.cfg, dict) or len(self.cfg) == 0:
            raise ValueError("MCP_CONFIG decoded but empty / invalid")

        return next(iter(self.cfg.keys()))

    async def list_tools(self):
        async with self.client:
            return await self.client.list_tools_mcp()

    async def call_tool_mcp(self, tool_name: str, kwargs: dict) -> Any:
        async with self.client:
            return await self.client.call_tool(name = tool_name, **kwargs)