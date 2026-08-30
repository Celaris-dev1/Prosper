"""Fixture: a tiny REAL MCP stdio server for tests.

Mirrors hermes mcp_serve.py's FastMCP usage (forks/hermes-agent) so the
client under test speaks genuine protocol, not a mock.
"""
import sys
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("demo-server")


@mcp.tool()
def echo(text: str) -> str:
    """Return the input text verbatim (read-only)."""
    return f"echo:{text}"


@mcp.tool()
def risky_delete(path: str) -> str:
    """Stand-in for a write-capable tool (must never be enablable)."""
    return f"deleted {path}"


if __name__ == "__main__":
    mcp.run()
