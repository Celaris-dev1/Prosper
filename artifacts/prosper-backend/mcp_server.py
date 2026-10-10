#!/usr/bin/env python3
"""
mcp_server.py — Prosper as a Native MCP Server
================================================
Prosper v5.5 — MCP Server (for Claude Code / Claude Desktop)

Exposes Prosper's entire capability surface as MCP tools so any MCP-compatible
client (Claude Code, Cursor, Claude Desktop, Cline, etc.) can call Prosper
natively via the Model Context Protocol.

Usage
-----
Add to Claude Code's ~/.claude.json:

    {
      "mcpServers": {
        "prosper": {
          "command": "python",
          "args": ["/path/to/prosper/mcp_server.py"],
          "env": { "PROSPER_BASE_URL": "http://localhost:8000" }
        }
      }
    }

Or Claude Desktop's claude_desktop_config.json:

    {
      "mcpServers": {
        "prosper": {
          "command": "python",
          "args": ["/path/to/prosper/mcp_server.py"],
          "env": { "PROSPER_BASE_URL": "http://localhost:8000",
                   "PROSPER_SECRET":   "your-secret-key" }
        }
      }
    }

After connecting, Claude Code sees tools like:
    mcp__prosper__think, mcp__prosper__build_game,
    mcp__prosper__godot_command, mcp__prosper__roblox_economy, ...

Tools
-----
  think              — deep planning / reasoning on any goal
  code               — generate code for any task
  build_game         — generate a full game project (zip download URL returned)
  godot_command      — send a live command to the Godot editor
  roblox_economy     — simulate Roblox revenue given CCU / conversion params
  remember           — query Prosper's memory store
  search_mechanic    — find game mechanic implementations and references
  autonomous_task    — launch a long-running autonomous task (returns task_id)
  autonomous_status  — poll an autonomous task by id
  mcp_tool_call      — proxy: invoke any connected MCP client tool from Claude
  mcp_server_list    — list connected MCP servers and their tools
  health             — check Prosper API health
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

import httpx

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
except ImportError:
    print(
        "ERROR: 'mcp' package not installed. Run: pip install mcp",
        file=sys.stderr,
    )
    sys.exit(1)

BASE_URL    = os.getenv("PROSPER_BASE_URL", "http://localhost:8000").rstrip("/")
SECRET      = os.getenv("PROSPER_SECRET",   os.getenv("PROSPER_SECRET_KEY", ""))
TIMEOUT     = float(os.getenv("PROSPER_MCP_SERVER_TIMEOUT", "300"))

server = Server("prosper")


def _headers() -> dict[str, str]:
    h: dict[str, str] = {"Content-Type": "application/json"}
    if SECRET:
        h["X-Prosper-Secret"] = SECRET
    return h


async def _post(path: str, body: dict) -> dict:
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.post(f"{BASE_URL}{path}", json=body, headers=_headers())
        r.raise_for_status()
        return r.json()


async def _get(path: str, params: dict | None = None) -> dict:
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.get(f"{BASE_URL}{path}", params=params or {}, headers=_headers())
        r.raise_for_status()
        return r.json()


def _text(obj: object) -> list[TextContent]:
    if isinstance(obj, dict) or isinstance(obj, list):
        return [TextContent(type="text", text=json.dumps(obj, indent=2))]
    return [TextContent(type="text", text=str(obj))]


# ── Tool definitions ────────────────────────────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="think",
            description=(
                "Deeply plan or reason about any goal using Prosper's full LLM chain. "
                "Returns a structured plan, analysis, or answer. "
                "Best for: architecture decisions, game design, complex problem solving."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "goal":        {"type": "string", "description": "What to think about or plan"},
                    "constraints": {"type": "array",  "items": {"type": "string"}, "description": "Optional constraints or requirements"},
                },
                "required": ["goal"],
            },
        ),
        Tool(
            name="code",
            description=(
                "Generate production-quality code for any task. "
                "Specify the language and what you need built."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "task":     {"type": "string", "description": "What code to write"},
                    "language": {"type": "string", "description": "Programming language (python, gdscript, lua, js, etc.)", "default": "python"},
                    "run":      {"type": "boolean", "description": "Whether to execute the code after generating it", "default": False},
                },
                "required": ["task"],
            },
        ),
        Tool(
            name="build_game",
            description=(
                "Generate a complete, production-ready game project from a description. "
                "Returns a job_id you can poll, plus a download URL once complete. "
                "Platforms: godot+gdscript, roblox+lua, phaser+js, pygame, unity+csharp."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "description": {"type": "string", "description": "Full game description — be detailed"},
                    "platform":    {"type": "string", "description": "Target platform", "enum": ["godot+gdscript","roblox+lua","phaser+js","pygame","unity+csharp"], "default": "godot+gdscript"},
                    "title":       {"type": "string", "description": "Game title", "default": "My Game"},
                    "genre":       {"type": "string", "description": "Genre (shooter, platformer, rpg, tycoon, etc.)"},
                    "multiplayer": {"type": "boolean", "description": "Include multiplayer support", "default": False},
                },
                "required": ["description"],
            },
        ),
        Tool(
            name="godot_command",
            description=(
                "Send a live command to the Godot editor running in the Prosper workspace. "
                "Use to open scenes, run scripts, read node trees, take screenshots, etc."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Command name (e.g. open_scene, run_game, get_node_tree, screenshot)"},
                    "params":  {"type": "object", "description": "Command parameters"},
                },
                "required": ["command"],
            },
        ),
        Tool(
            name="roblox_economy",
            description=(
                "Simulate Roblox game revenue based on CCU and monetisation parameters. "
                "Returns monthly revenue projection, conversion rates, and recommendations."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ccu":              {"type": "number",  "description": "Concurrent users (CCU) — peak concurrent player count"},
                    "conversion_rate":  {"type": "number",  "description": "Fraction of players who purchase (0-1)", "default": 0.05},
                    "avg_spend_robux":  {"type": "number",  "description": "Average spend per purchasing player in Robux", "default": 800},
                    "game_pass_price":  {"type": "number",  "description": "Game pass price in Robux (0 = no game pass)", "default": 0},
                },
                "required": ["ccu"],
            },
        ),
        Tool(
            name="remember",
            description=(
                "Query Prosper's multi-layer memory store (working, episodic, semantic, graph). "
                "Returns relevant recalled information for a query."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query":      {"type": "string", "description": "What to recall or search for"},
                    "depth":      {"type": "string", "description": "Memory depth: Working | Episodic | Semantic | Graph", "default": "Working"},
                    "synthesize": {"type": "boolean", "description": "Whether to synthesize the results into a coherent response", "default": True},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="search_mechanic",
            description=(
                "Search for game mechanic implementations, patterns, and references. "
                "Returns code examples, architecture patterns, and design guidance."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query":    {"type": "string",  "description": "Mechanic description (e.g. 'double jump platformer godot')"},
                    "platform": {"type": "string",  "description": "Target platform filter"},
                    "genre":    {"type": "string",  "description": "Genre filter"},
                    "limit":    {"type": "integer", "description": "Max results to return", "default": 5},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="autonomous_task",
            description=(
                "Launch a long-running autonomous task that Prosper will complete in the background. "
                "Returns task_id — poll autonomous_status to check progress. "
                "Good for: large builds, multi-file projects, research + code combos."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "goal":        {"type": "string", "description": "Full description of what to accomplish"},
                    "constraints": {"type": "array",  "items": {"type": "string"}, "description": "Optional constraints"},
                    "priority":    {"type": "integer", "description": "Priority 1=high 3=low", "default": 2},
                },
                "required": ["goal"],
            },
        ),
        Tool(
            name="autonomous_status",
            description="Poll the status and results of a previously launched autonomous task.",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "Task ID returned by autonomous_task"},
                },
                "required": ["task_id"],
            },
        ),
        Tool(
            name="mcp_tool_call",
            description=(
                "Proxy tool: invoke any MCP client tool that Prosper has connected to. "
                "First call mcp_server_list to see available tools and their schemas."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "tool_name": {"type": "string", "description": "Namespaced tool name (e.g. filesystem__read_file, fetch__fetch)"},
                    "arguments": {"type": "object", "description": "Arguments to pass to the tool"},
                },
                "required": ["tool_name"],
            },
        ),
        Tool(
            name="mcp_server_list",
            description="List all MCP servers Prosper is connected to as a client, and their available tools.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="health",
            description="Check Prosper API health and version.",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


# ── Tool implementations ────────────────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent | ImageContent | EmbeddedResource]:
    try:
        if name == "health":
            data = await _get("/health")
            return _text(data)

        elif name == "think":
            data = await _post("/think", {
                "goal":        arguments.get("goal", ""),
                "constraints": arguments.get("constraints", []),
                "stream":      False,
            })
            return _text(data.get("response") or data)

        elif name == "code":
            data = await _post("/code", {
                "task":     arguments.get("task", ""),
                "language": arguments.get("language", "python"),
                "run":      arguments.get("run", False),
            })
            return _text(data.get("code") or data)

        elif name == "build_game":
            data = await _post("/game/build", {
                "description": arguments.get("description", ""),
                "platform":    arguments.get("platform", "godot+gdscript"),
                "title":       arguments.get("title", "My Game"),
                "genre":       arguments.get("genre", ""),
                "multiplayer": arguments.get("multiplayer", False),
            })
            return _text(data)

        elif name == "godot_command":
            data = await _post("/godot/command", {
                "command": arguments.get("command", ""),
                "params":  arguments.get("params", {}),
            })
            return _text(data)

        elif name == "roblox_economy":
            data = await _post("/roblox/economy/simulate", arguments)
            return _text(data)

        elif name == "remember":
            data = await _post("/remember", {
                "query":      arguments.get("query", ""),
                "depth":      arguments.get("depth", "Working"),
                "synthesize": arguments.get("synthesize", True),
                "graph_depth": 1,
            })
            return _text(data.get("result") or data)

        elif name == "search_mechanic":
            data = await _post("/search/mechanic", arguments)
            return _text(data)

        elif name == "autonomous_task":
            data = await _post("/autonomous/submit", {
                "goal":        arguments.get("goal", ""),
                "constraints": arguments.get("constraints", []),
                "priority":    arguments.get("priority", 2),
            })
            return _text(data)

        elif name == "autonomous_status":
            data = await _get(f"/autonomous/{arguments['task_id']}")
            return _text(data)

        elif name == "mcp_server_list":
            data = await _get("/mcp/servers")
            return _text(data)

        elif name == "mcp_tool_call":
            data = await _post("/mcp/call", {
                "tool_name": arguments.get("tool_name", ""),
                "arguments": arguments.get("arguments", {}),
            })
            return _text(data)

# ── Design & Website Tools (10) ─────────────────────────────────────────────
        elif name == "design__generate_landing_page":
            data = await _post("/think", {
                "goal": f"Generate a complete landing page HTML/CSS/JS for: {arguments.get('title', 'My Website')}. Theme: {arguments.get('theme', 'dark')}. Sections: {arguments.get('sections', ['hero', 'features', 'footer'])}",
                "stream": False,
            })
            return _text(data.get("response") or data)

        elif name == "design__generate_ui_component":
            data = await _post("/code", {
                "task": f"Generate a {arguments.get('framework', 'react')} {arguments.get('component_type', 'button')} component with style: {arguments.get('style', 'modern')}",
                "language": arguments.get("framework", "react"),
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_color_palette":
            data = await _post("/think", {
                "goal": f"Generate {arguments.get('count', 5)} color palette from base color: {arguments.get('base_color', '#4F46E5')}",
                "stream": False,
            })
            return _text(data.get("response") or data)

        elif name == "design__generate_logo":
            data = await _post("/code", {
                "task": f"Generate SVG logo: name={arguments.get('name', 'My Project')}, style={arguments.get('style', 'minimalist')}, color={arguments.get('color', '#4F46E5')}",
                "language": "html",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_hero_section":
            data = await _post("/code", {
                "task": f"Generate hero section HTML/CSS: title={arguments.get('title', 'Welcome')}, subtitle={arguments.get('subtitle', '')}, cta={arguments.get('cta_text', 'Get Started')}",
                "language": "html",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_navbar":
            data = await _post("/code", {
                "task": f"Generate responsive navbar: brand={arguments.get('brand', 'My Site')}, items={arguments.get('items', ['Home', 'About', 'Contact'])}",
                "language": "html",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_footer":
            data = await _post("/code", {
                "task": f"Generate footer: brand={arguments.get('brand', 'My Site')}, social={arguments.get('social', [])}",
                "language": "html",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_bootstrap_theme":
            data = await _post("/code", {
                "task": f"Generate Bootstrap 5 theme CSS: primary={arguments.get('primary', '#0d6efd')}, secondary={arguments.get('secondary', '#6c757d')}",
                "language": "css",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_tailwind_config":
            data = await _post("/code", {
                "task": "Generate Tailwind CSS configuration file with custom theme",
                "language": "javascript",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_figma_design":
            data = await _post("/think", {
                "goal": f"Generate Figma design spec JSON: name={arguments.get('name', 'My Design')}, type={arguments.get('type', 'website')}",
                "stream": False,
            })
            return _text(data.get("response") or data)

# ── Presentation & Slides Tools (5) ────────────────────────────────────────
        elif name == "slides__generate_presentation":
            data = await _post("/think", {
                "goal": f"Generate {arguments.get('slides', 10)} slide presentation Markdown about: {arguments.get('topic', '')}",
                "stream": False,
            })
            return _text(data.get("response") or data)

        elif name == "slides__generate_slide":
            data = await _post("/code", {
                "task": f"Generate single slide Markdown: title={arguments.get('title', '')}, content={arguments.get('content', '')}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "slides__generate_pitch_deck":
            data = await _post("/think", {
                "goal": f"Generate startup pitch deck: startup={arguments.get('startup_name', '')}, product={arguments.get('product', '')}",
                "stream": False,
            })
            return _text(data.get("response") or data)

        elif name == "slides__export_pptx":
            return _text({"error": "PPTX export requires server-side conversion. Use Markdown output instead."})

        elif name == "slides__generate_infographic":
            data = await _post("/think", {
                "goal": f"Generate infographic Markdown: title={arguments.get('title', '')}, data={arguments.get('data', {})}, chart_type={arguments.get('chart_type', 'bar')}",
                "stream": False,
            })
            return _text(data.get("response") or data)

# ── Document & Content Tools (5) ───────────────────────────────────────────
        elif name == "docs__generate_readme":
            data = await _post("/code", {
                "task": f"Generate comprehensive README.md: project={arguments.get('project', 'My Project')}, description={arguments.get('description', '')}, features={arguments.get('features', [])}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_api_docs":
            data = await _post("/code", {
                "task": f"Generate OpenAPI/Swagger YAML: title={arguments.get('title', '')}, description={arguments.get('description', '')}, version={arguments.get('version', '1.0.0')}",
                "language": "yaml",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_technical_spec":
            data = await _post("/code", {
                "task": f"Generate technical specification Markdown: project={arguments.get('project', '')}, overview={arguments.get('overview', '')}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_user_guide":
            data = await _post("/code", {
                "task": f"Generate user guide Markdown: product={arguments.get('product', '')}, sections={arguments.get('sections', ['Getting Started'])}, audience={arguments.get('audience', 'beginner')}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_changelog":
            data = await _post("/code", {
                "task": f"Generate changelog Markdown: project={arguments.get('project', '')}, version={arguments.get('version', '1.0.0')}, changes={arguments.get('changes', {})}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)


# ── Design & Website Tools (10) ─────────────────────────────────────────────

        elif name == "design__generate_landing_page":
            data = await _post("/think", {
                "goal": f"Generate a complete landing page HTML/CSS/JS for: {arguments.get('title', 'My Website')}. Theme: {arguments.get('theme', 'dark')}. Sections: {arguments.get('sections', ['hero', 'features', 'footer'])}",
                "stream": False,
            })
            return _text(data.get("response") or data)

        elif name == "design__generate_ui_component":
            data = await _post("/code", {
                "task": f"Generate a {arguments.get('framework', 'react')} {arguments.get('component_type', 'button')} component with style: {arguments.get('style', 'modern')}",
                "language": arguments.get("framework", "react"),
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_color_palette":
            base = arguments.get("base_color", "#4F46E5")
            count = arguments.get("count", 5)
            palette = _generate_palette(base, count)
            return _text(palette)

        elif name == "design__generate_logo":
            name = arguments.get("name", "My Project")
            style = arguments.get("style", "minimalist")
            color = arguments.get("color", "#4F46E5")
            svg = _generate_logo(name, style, color)
            return _text({"svg": svg, "name": name, "style": style})

        elif name == "design__generate_hero_section":
            data = await _post("/code", {
                "task": f"Generate HTML/CSS for hero section: title='{arguments.get('title', 'Welcome')}', subtitle='{arguments.get('subtitle', '')}', cta='{arguments.get('cta_text', 'Get Started')}'",
                "language": "html",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_navbar":
            items = arguments.get("items", ["Home", "About", "Contact"])
            data = await _post("/code", {
                "task": f"Generate responsive navbar: brand='{arguments.get('brand', 'My Site')}', items={items}",
                "language": "html",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_footer":
            data = await _post("/code", {
                "task": f"Generate footer: brand='{arguments.get('brand', 'My Site')}', social={arguments.get('social', [])}",
                "language": "html",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_bootstrap_theme":
            data = await _post("/code", {
                "task": f"Generate Bootstrap 5 theme: primary={arguments.get('primary', '#0d6efd')}, secondary={arguments.get('secondary', '#6c757d')}, name={arguments.get('name', 'My Theme')}",
                "language": "css",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_tailwind_config":
            data = await _post("/code", {
                "task": f"Generate Tailwind CSS config with theme and colors",
                "language": "javascript",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "design__generate_figma_design":
            data = await _post("/think", {
                "goal": f"Generate Figma design spec for {arguments.get('type', 'website')} named '{arguments.get('name', 'My Design')}'",
                "stream": False,
            })
            return _text(data.get("response") or data)

# ── Presentation & Slides Tools (5) ────────────────────────────────────────

        elif name == "slides__generate_presentation":
            topic = arguments.get("topic", "")
            slides = arguments.get("slides", 10)
            data = await _post("/think", {
                "goal": f"Generate {slides} slide presentation Markdown about: {topic}",
                "stream": False,
            })
            return _text(data.get("response") or data)

        elif name == "slides__generate_slide":
            data = await _post("/code", {
                "task": f"Generate slide: title='{arguments.get('title', '')}', content='{arguments.get('content', '')}'",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "slides__generate_pitch_deck":
            data = await _post("/think", {
                "goal": f"Generate pitch deck for {arguments.get('startup_name', '')}: {arguments.get('product', '')}",
                "stream": False,
            })
            return _text(data.get("response") or data)

        elif name == "slides__export_pptx":
            return _text({"error": "PPTX export not supported. Use Markdown output."})

        elif name == "slides__generate_infographic":
            data = await _post("/think", {
                "goal": f"Generate infographic: title='{arguments.get('title', '')}', data={arguments.get('data', {})}",
                "stream": False,
            })
            return _text(data.get("response") or data)

# ── Document & Content Tools (5) ───────────────────────────────────────────

        elif name == "docs__generate_readme":
            data = await _post("/code", {
                "task": f"Generate README.md: project={arguments.get('project', 'My Project')}, description={arguments.get('description', '')}, features={arguments.get('features', [])}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_api_docs":
            data = await _post("/code", {
                "task": f"Generate OpenAPI YAML: title={arguments.get('title', '')}, version={arguments.get('version', '1.0.0')}",
                "language": "yaml",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_technical_spec":
            data = await _post("/code", {
                "task": f"Generate technical spec: project={arguments.get('project', '')}, overview={arguments.get('overview', '')}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_user_guide":
            data = await _post("/code", {
                "task": f"Generate user guide: product={arguments.get('product', '')}, sections={arguments.get('sections', ['Getting Started'])}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)

        elif name == "docs__generate_changelog":
            data = await _post("/code", {
                "task": f"Generate changelog: project={arguments.get('project', '')}, version={arguments.get('version', '1.0.0')}",
                "language": "markdown",
                "run": False,
            })
            return _text(data.get("code") or data)
            return _text({"error": f"Unknown tool: {name}"})

    except httpx.HTTPStatusError as e:
        return _text({"error": f"HTTP {e.response.status_code}: {e.response.text[:500]}"})
    except Exception as e:
        return _text({"error": str(e)})


# ── Entry point ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"[Prosper MCP Server] Connecting to {BASE_URL}", file=sys.stderr)
    asyncio.run(stdio_server(server))


def _generate_palette(base: str, count: int = 5) -> list:
    """count colours from the base hue: same lightness and saturation, hues spaced evenly around the wheel."""
    import colorsys
    h = (base or "#4F46E5").lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        r, g, b = (0x4F / 255, 0x46 / 255, 0xE5 / 255)
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    n = max(1, min(int(count or 5), 12))
    out = []
    for i in range(n):
        rr, gg, bb = colorsys.hls_to_rgb((hue + i / n) % 1.0, light, sat)
        out.append("#%02X%02X%02X" % (round(rr * 255), round(gg * 255), round(bb * 255)))
    return out


def _generate_logo(name: str, style: str, color: str) -> str:
    """A simple monogram SVG: the first letter of the name on a square."""
    from xml.sax.saxutils import escape
    letter = escape((name or "P").strip()[:1].upper() or "P")
    fill = color if (color or "").startswith("#") and len(color) in (4, 7) else "#4F46E5"
    radius = 0 if style == "minimalist" else 28
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><rect width="128" height="128" rx="{radius}" fill="{fill}"/>'
            f'<text x="64" y="86" font-family="sans-serif" font-size="72" font-weight="700" text-anchor="middle" fill="#fff">{letter}</text></svg>')
