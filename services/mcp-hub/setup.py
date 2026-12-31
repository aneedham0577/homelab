"""Unified FastMCP Hub service."""
from __future__ import annotations

from setup.service import Service


class MCPHubService(Service):
    name = "mcp-hub"


service = MCPHubService()
