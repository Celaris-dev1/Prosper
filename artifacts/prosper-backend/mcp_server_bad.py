#!/usr/bin/env python3
"""
mcp_server.py — Prosper as a Native MCP Server
================================================
Prosper v5.51 — MCP Server (for Claude Code / Claude Desktop)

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
"env": { "PROSPER_BASE_URL": "http://localhost:8000", "PROSPER_SECRET": "your-secret-key" }
}
}
}

After connecting, Claude Code sees tools like:
mcp__prosper__think, mcp__prosper__build_game,
mcp__prosper__godot_command, mcp__prosper__roblox_economy,
mcp__prosper__design__generate_landing_page, mcp__prosper__slides__generate_presentation, ...

Tools
-----
think — deep planning / reasoning on any goal
code — generate code for any task
build_game — generate a full game project (zip download URL returned)
godot_command — send a live command to the Godot editor
roblox_economy — simulate Roblox revenue given CCU / conversion params
remember — query Prosper's memory store
search_mechanic — find game mechanic implementations and references
autonomous_task — launch a long-running autonomous task (returns task_id)
autonomous_status — poll an autonomous task by id
mcp_tool_call — proxy: invoke any connected MCP client tool from Claude
mcp_server_list — list connected MCP servers and their tools
health — check Prosper API health

# NEW: Design & Website Tools (10)
design__generate_landing_page — Generate complete landing page HTML/CSS/JS
design__generate_ui_component — Generate React/Vue/Svelte component
design__generate_color_palette — Generate color palette from theme
design__generate_logo — Generate SVG logo
design__generate_hero_section — Generate hero section with CTA
design__generate_navbar — Generate responsive navigation bar
design__generate_footer — Generate website footer
design__generate_bootstrap_theme — Generate Bootstrap 5 theme
design__generate_tailwind_config — Generate Tailwind CSS config
design__generate_figma_design — Generate Figma design spec (JSON)

# NEW: Presentation & Slides Tools (5)
slides__generate_presentation — Generate complete slide deck (Markdown)
slides__generate_slide — Generate single slide
slides__generate_pitch_deck — Generate startup pitch deck
slides__export_pptx — Convert to PowerPoint (if server supports)
slides__generate_infographic — Generate infographic with data visualization

# NEW: Document & Content Tools (5)
docs__generate_readme — Generate comprehensive README.md
docs__generate_api_docs — Generate OpenAPI/Swagger documentation
docs__generate_technical_spec — Generate technical specification
docs__generate_user_guide — Generate user guide
docs__generate_changelog — Generate changelog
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

BASE_URL = os.getenv("PROSPER_BASE_URL", "http://localhost:8000").rstrip("/")
SECRET = os.getenv("PROSPER_SECRET", os.getenv("PROSPER_SECRET_KEY", ""))
TIMEOUT = float(os.getenv("PROSPER_MCP_SERVER_TIMEOUT", "300"))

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
 # ── Original Prosper Tools ────────────────────────────────────────────────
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
 "goal": {"type": "string", "description": "What to think about or plan"},
 "constraints": {"type": "array", "items": {"type": "string"}, "description": "Optional constraints or requirements"},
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
 "task": {"type": "string", "description": "What code to write"},
 "language": {"type": "string", "description": "Programming language (python, gdscript, lua, js, etc.)", "default": "python"},
 "run": {"type": "boolean", "description": "Whether to execute the code after generating it", "default": False},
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
 "platform": {"type": "string", "description": "Target platform", "enum": ["godot+gdscript","roblox+lua","phaser+js","pygame","unity+csharp"], "default": "godot+gdscript"},
 "title": {"type": "string", "description": "Game title", "default": "My Game"},
 "genre": {"type": "string", "description": "Genre (shooter, platformer, rpg, tycoon, etc.)"},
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
 "params": {"type": "object", "description": "Command parameters"},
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
 "ccu": {"type": "number", "description": "Concurrent users (CCU) — peak concurrent player count"},
 "conversion_rate": {"type": "number", "description": "Fraction of players who purchase (0-1)", "default": 0.05},
 "avg_spend_robux": {"type": "number", "description": "Average spend per purchasing player in Robux", "default": 800},
 "game_pass_price": {"type": "number", "description": "Game pass price in Robux (0 = no game pass)", "default": 0},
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
 "query": {"type": "string", "description": "What to recall or search for"},
 "depth": {"type": "string", "description": "Memory depth: Working | Episodic | Semantic | Graph", "default": "Working"},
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
 "query": {"type": "string", "description": "Mechanic description (e.g. 'double jump platformer godot')"},
 "platform": {"type": "string", "description": "Target platform filter"},
 "genre": {"type": "string", "description": "Genre filter"},
 "limit": {"type": "integer", "description": "Max results to return", "default": 5},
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
 "goal": {"type": "string", "description": "Full description of what to accomplish"},
 "constraints": {"type": "array", "items": {"type": "string"}, "description": "Optional constraints"},
 "priority": {"type": "integer", "description": "Priority 1=high 3=low", "default": 2},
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
 # ── Design & Website Tools (10) ──────────────────────────────────────────────
 Tool(
 name="design__generate_landing_page",
 description=(
 "Generate a complete landing page with HTML, CSS, and JavaScript. "
 "Returns full code ready to deploy."
 ),
 inputSchema={
 "type": "object",
 "properties": {
 "title": {"type": "string", "description": "Website title"},
 "theme": {"type": "string", "description": "Color theme (dark, light, cyberpunk, minimal, etc.)", "default": "dark"},
 "sections": {"type": "array", "items": {"type": "string"}, "description": "Sections to include (hero, features, testimonials, pricing, footer)", "default": ["hero", "features", "footer"]},
 "framework": {"type": "string", "description": "CSS framework (none, bootstrap, tailwind)", "default": "none"},
 },
 "required": ["title"],
 },
 ),
 Tool(
 name="design__generate_ui_component",
 description="Generate a React, Vue, or Svelte component with styling.",
 inputSchema={
 "type": "object",
 "properties": {
 "component_type": {"type": "string", "description": "Component type (navbar, card, modal, button, form, etc.)"},
 "framework": {"type": "string", "description": "Framework (react, vue, svelte, html)", "default": "react"},
 "props": {"type": "object", "description": "Component props as key-value pairs"},
 "style": {"type": "string", "description": "Style preset (modern, minimal, glassmorphic, neon)", "default": "modern"},
 },
 "required": ["component_type"],
 },
 ),
 Tool(
 name="design__generate_color_palette",
 description="Generate a color palette from a base color or theme.",
 inputSchema={
 "type": "object",
 "properties": {
 "base_color": {"type": "string", "description": "Hex color to base palette on (e.g., #4F46E5)"},
 "theme": {"type": "string", "description": "Theme name (ocean, forest, sunset, cyberpunk, etc.)"},
 "count": {"type": "integer", "description": "Number of colors to generate", "default": 5, "minimum": 3, "maximum": 10},
 },
 },
 ),
 Tool(
 name="design__generate_logo",
 description="Generate an SVG logo for your project.",
 inputSchema={
 "type": "object",
 "properties": {
 "name": {"type": "string", "description": "Company/project name"},
 "style": {"type": "string", "description": "Logo style (minimalist, modern, vintage, 3d, flat)", "default": "minimalist"},
 "icon": {"type": "string", "description": "Icon type (rocket, game, sword, shield, abstract)"},
 "color": {"type": "string", "description": "Primary color (hex or name)", "default": "#4F46E5"},
 },
 "required": ["name"],
 },
 ),
 Tool(
 name="design__generate_hero_section",
 description="Generate a hero section with call-to-action.",
 inputSchema={
 "type": "object",
 "properties": {
 "title": {"type": "string", "description": "Main headline"},
 "subtitle": {"type": "string", "description": "Subtitle/description"},
 "cta_text": {"type": "string", "description": "Call-to-action button text", "default": "Get Started"},
 "cta_link": {"type": "string", "description": "CTA button link", "default": "#"},
 "theme": {"type": "string", "description": "Color theme", "default": "dark"},
 },
 "required": ["title"],
 },
 ),
 Tool(
 name="design__generate_navbar",
 description="Generate a responsive navigation bar.",
 inputSchema={
 "type": "object",
 "properties": {
 "brand": {"type": "string", "description": "Brand/logo name"},
 "items": {"type": "array", "items": {"type": "string"}, "description": "Menu items", "default": ["Home", "About", "Contact"]},
 "theme": {"type": "string", "description": "Color theme", "default": "dark"},
 "framework": {"type": "string", "description": "CSS framework", "default": "none"},
 },
 "required": ["brand"],
 },
 ),
 Tool(
 name="design__generate_footer",
 description="Generate a website footer with links and info.",
 inputSchema={
 "type": "object",
 "properties": {
 "brand": {"type": "string", "description": "Brand name"},
 "links": {"type": "object", "description": "Link categories with items", "default": {}},
 "social": {"type": "array", "items": {"type": "string"}, "description": "Social media links"},
 "theme": {"type": "string", "description": "Color theme", "default": "dark"},
 },
 "required": ["brand"],
 },
 ),
 Tool(
 name="design__generate_bootstrap_theme",
 description="Generate a complete Bootstrap 5 theme with custom colors and components.",
 inputSchema={
 "type": "object",
 "properties": {
 "primary": {"type": "string", "description": "Primary color hex", "default": "#0d6efd"},
 "secondary": {"type": "string", "description": "Secondary color hex", "default": "#6c757d"},
 "name": {"type": "string", "description": "Theme name"},
 "dark_mode": {"type": "boolean", "description": "Enable dark mode", "default": False},
 },
 },
 ),
 Tool(
 name="design__generate_tailwind_config",
 description="Generate a Tailwind CSS configuration file.",
 inputSchema={
 "type": "object",
 "properties": {
 "theme": {"type": "object", "description": "Tailwind theme configuration"},
 "colors": {"type": "object", "description": "Custom color palette"},
 "fonts": {"type": "object", "description": "Font families"},
 },
 },
 ),
 Tool(
 name="design__generate_figma_design",
 description="Generate a Figma design specification (JSON format for import).",
 inputSchema={
 "type": "object",
 "properties": {
 "name": {"type": "string", "description": "Design name"},
 "type": {"type": "string", "description": "Design type (website, app, icon, logo)", "default": "website"},
 "pages": {"type": "array", "items": {"type": "string"}, "description": "Page names to create"},
 "style": {"type": "string", "description": "Design style", "default": "modern"},
 },
 "required": ["name"],
 },
 ),
 # ── Presentation & Slides Tools (5) ────────────────────────────────────────
 Tool(
 name="slides__generate_presentation",
 description="Generate a complete slide presentation in Markdown format.",
 inputSchema={
 "type": "object",
 "properties": {
 "topic": {"type": "string", "description": "Presentation topic"},
 "slides": {"type": "integer", "description": "Number of slides", "default": 10, "minimum": 1, "maximum": 50},
 "format": {"type": "string", "description": "Output format (markdown, html, pdf)", "default": "markdown"},
 "theme": {"type": "string", "description": "Slide theme", "default": "default"},
 },
 "required": ["topic"],
 },
 ),
 Tool(
 name="slides__generate_slide",
 description="Generate a single slide with content.",
 inputSchema={
 "type": "object",
 "properties": {
 "title": {"type": "string", "description": "Slide title"},
 "content": {"type": "string", "description": "Slide content (bullet points or paragraphs)"},
 "layout": {"type": "string", "description": "Slide layout (title, title_and_content, image, split)", "default": "title_and_content"},
 "theme": {"type": "string", "description": "Color theme", "default": "default"},
 },
 "required": ["title"],
 },
 ),
 Tool(
 name="slides__generate_pitch_deck",
 description="Generate a startup pitch deck with standard sections.",
 inputSchema={
 "type": "object",
 "properties": {
 "startup_name": {"type": "string", "description": "Startup name"},
 "product": {"type": "string", "description": "Product description"},
 "tagline": {"type": "string", "description": "One-line pitch"},
 "problem": {"type": "string", "description": "Problem being solved"},
 "solution": {"type": "string", "description": "Your solution"},
 "market": {"type": "string", "description": "Market size/opportunity"},
 "traction": {"type": "string", "description": "Current traction"},
 "ask": {"type": "string", "description": "What you're asking for"},
 },
 "required": ["startup_name", "product"],
 },
 ),
 Tool(
 name="slides__export_pptx",
 description="Convert a slide deck to PowerPoint format (requires server-side conversion).",
 inputSchema={
 "type": "object",
 "properties": {
 "markdown": {"type": "string", "description": "Slide deck in Markdown format"},
 "output_path": {"type": "string", "description": "Where to save the PPTX file"},
 },
 "required": ["markdown"],
 },
 ),
 Tool(
 name="slides__generate_infographic",
 description="Generate an infographic slide with data visualization.",
 inputSchema={
 "type": "object",
 "properties": {
 "title": {"type": "string", "description": "Infographic title"},
 "data": {"type": "object", "description": "Data to visualize (key-value pairs)"},
 "chart_type": {"type": "string", "description": "Chart type (bar, pie, line, scatter)", "default": "bar"},
 "theme": {"type": "string", "description": "Color theme", "default": "default"},
 },
 "required": ["title", "data"],
 },
 ),
 # ── Document & Content Tools (5) ───────────────────────────────────────────
 Tool(
 name="docs__generate_readme",
 description="Generate a comprehensive README.md file for a project.",
 inputSchema={
 "type": "object",
 "properties": {
 "project": {"type": "string", "description": "Project name", "default": "My Project"},
 "description": {"type": "string", "description": "Project description"},
 "features": {"type": "array", "items": {"type": "string"}, "description": "List of features"},
 "installation": {"type": "string", "description": "Installation instructions"},
 "usage": {"type": "string", "description": "Usage examples"},
 "license": {"type": "string", "description": "License type", "default": "MIT"},
 },
 },
 ),
 Tool(
 name="docs__generate_api_docs",
 description="Generate OpenAPI/Swagger documentation for an API.",
 inputSchema={
 "type": "object",
 "properties": {
 "title": {"type": "string", "description": "API title"},
 "description": {"type": "string", "description": "API description"},
 "version": {"type": "string", "description": "API version", "default": "1.0.0"},
 "endpoints": {"type": "array", "items": {"type": "object"}, "description": "List of endpoints"},
 "servers": {"type": "array", "items": {"type": "string"}, "description": "API servers"},
 },
 "required": ["title"],
 },
 ),
 Tool(
 name="docs__generate_technical_spec",
 description="Generate a technical specification document.",
 inputSchema={
 "type": "object",
 "properties": {
 "project": {"type": "string", "description": "Project name"},
 "overview": {"type": "string", "description": "Project overview"},
 "requirements": {"type": "array", "items": {"type": "string"}, "description": "Technical requirements"},
 "architecture": {"type": "string", "description": "System architecture"},
 "technologies": {"type": "array", "items": {"type": "string"}, "description": "Technologies used"},
 "timeline": {"type": "string", "description": "Project timeline"},
 },
 "required": ["project"],
 },
 ),
 Tool(
 name="docs__generate_user_guide",
 description="Generate a user guide/documentation.",
 inputSchema={
 "type": "object",
 "properties": {
 "product": {"type": "string", "description": "Product name"},
 "sections": {"type": "array", "items": {"type": "string"}, "description": "Guide sections", "default": ["Getting Started", "Usage", "Troubleshooting"]},
 "audience": {"type": "string", "description": "Target audience (beginner, intermediate, advanced)", "default": "beginner"},
 },
 "required": ["product"],
 },
 ),
 Tool(
 name="docs__generate_changelog",
 description="Generate a changelog in standard format.",
 inputSchema={
 "type": "object",
 "properties": {
 "project": {"type": "string", "description": "Project name"},
 "version": {"type": "string", "description": "Current version", "default": "1.0.0"},
 "changes": {"type": "object", "description": "Changes by category", "default": {}},
 "date": {"type": "string", "description": "Release date (YYYY-MM-DD)"},
 },
 "required": ["project"],
 },
 ),
 ]


# ── Tool implementations ────────────────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent | ImageContent | EmbeddedResource]:
 try:
 # ── Original Prosper Tools ─────────────────────────────────────────────
 if name == "health":
 data = await _get("/health")
 return _text(data)

 elif name == "think":
 data = await _post("/think", {
 "goal": arguments.get("goal", ""),
 "constraints": arguments.get("constraints", []),
 "stream": False,
 })
 return _text(data.get("response") or data)

 elif name == "code":
 data = await _post("/code", {
 "task": arguments.get("task", ""),
 "language": arguments.get("language", "python"),
 "run": arguments.get("run", False),
 })
 return _text(data.get("code") or data)

 elif name == "build_game":
 data = await _post("/game/build", {
 "description": arguments.get("description", ""),
 "platform": arguments.get("platform", "godot+gdscript"),
 "title": arguments.get("title", "My Game"),
 "genre": arguments.get("genre", ""),
 "multiplayer": arguments.get("multiplayer", False),
 })
 return _text(data)

 elif name == "godot_command":
 data = await _post("/godot/command", {
 "command": arguments.get("command", ""),
 "params": arguments.get("params", {}),
 })
 return _text(data)

 elif name == "roblox_economy":
 data = await _post("/roblox/economy/simulate", arguments)
 return _text(data)

 elif name == "remember":
 data = await _post("/remember", {
 "query": arguments.get("query", ""),
 "depth": arguments.get("depth", "Working"),
 "synthesize": arguments.get("synthesize", True),
 "graph_depth": 1,
 })
 return _text(data.get("result") or data)

 elif name == "search_mechanic":
 data = await _post("/search/mechanic", arguments)
 return _text(data)

 elif name == "autonomous_task":
 data = await _post("/autonomous/submit", {
 "goal": arguments.get("goal", ""),
 "constraints": arguments.get("constraints", []),
 "priority": arguments.get("priority", 2),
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

 # ── Design & Website Tools ─────────────────────────────────────────────
 elif name == "design__generate_landing_page":
 data = await _post("/design/landing", {
 "title": arguments.get("title", "My Website"),
 "theme": arguments.get("theme", "dark"),
 "sections": arguments.get("sections", ["hero", "features", "footer"]),
 "framework": arguments.get("framework", "none"),
 })
 return _text(data.get("code") or data)

 elif name == "design__generate_ui_component":
 data = await _post("/design/component", {
 "component_type": arguments.get("component_type", "button"),
 "framework": arguments.get("framework", "react"),
 "props": arguments.get("props", {}),
 "style": arguments.get("style", "modern"),
 })
 return _text(data.get("code") or data)

 elif name == "design__generate_color_palette":
 data = await _post("/design/colors", {
 "base_color": arguments.get("base_color"),
 "theme": arguments.get("theme"),
 "count": arguments.get("count", 5),
 })
 return _text(data.get("palette") or data)

 elif name == "design__generate_logo":
 data = await _post("/design/logo", {
 "name": arguments.get("name", "My Project"),
 "style": arguments.get("style", "minimalist"),
 "icon": arguments.get("icon"),
 "color": arguments.get("color", "#4F46E5"),
 })
 return _text(data.get("svg") or data)

 elif name == "design__generate_hero_section":
 data = await _post("/design/hero", {
 "title": arguments.get("title", "Welcome"),
 "subtitle": arguments.get("subtitle", ""),
 "cta_text": arguments.get("cta_text", "Get Started"),
 "cta_link": arguments.get("cta_link", "#"),
 "theme": arguments.get("theme", "dark"),
 })
 return _text(data.get("html") or data)

 elif name == "design__generate_navbar":
 data = await _post("/design/navbar", {
 "brand": arguments.get("brand", "My Site"),
 "items": arguments.get("items", ["Home", "About", "Contact"]),
 "theme": arguments.get("theme", "dark"),
 "framework": arguments.get("framework", "none"),
 })
 return _text(data.get("html") or data)

 elif name == "design__generate_footer":
 data = await _post("/design/footer", {
 "brand": arguments.get("brand", "My Site"),
 "links": arguments.get("links", {}),
 "social": arguments.get("social", []),
 "theme": arguments.get("theme", "dark"),
 })
 return _text(data.get("html") or data)

 elif name == "design__generate_bootstrap_theme":
 data = await _post("/design/bootstrap", {
 "primary": arguments.get("primary", "#0d6efd"),
 "secondary": arguments.get("secondary", "#6c757d"),
 "name": arguments.get("name", "My Theme"),
 "dark_mode": arguments.get("dark_mode", False),
 })
 return _text(data.get("css") or data)

 elif name == "design__generate_tailwind_config":
 data = await _post("/design/tailwind", {
 "theme": arguments.get("theme", {}),
 "colors": arguments.get("colors", {}),
 "fonts": arguments.get("fonts", {}),
 })
 return _text(data.get("config") or data)

 elif name == "design__generate_figma_design":
 data = await _post("/design/figma", {
 "name": arguments.get("name", "My Design"),
 "type": arguments.get("type", "website"),
 "pages": arguments.get("pages", []),
 "style": arguments.get("style", "modern"),
 })
 return _text(data.get("json") or data)

 # ── Presentation & Slides Tools ────────────────────────────────────────
 elif name == "slides__generate_presentation":
 data = await _post("/slides/generate", {
 "topic": arguments.get("topic", ""),
 "slides": arguments.get("slides", 10),
 "format": arguments.get("format", "markdown"),
 "theme": arguments.get("theme", "default"),
 })
 return _text(data.get("markdown") or data)

 elif name == "slides__generate_slide":
 data = await _post("/slides/slide", {
 "title": arguments.get("title", ""),
 "content": arguments.get("content", ""),
 "layout": arguments.get("layout", "title_and_content"),
 "theme": arguments.get("theme", "default"),
 })
 return _text(data.get("markdown") or data)

 elif name == "slides__generate_pitch_deck":
 data = await _post("/slides/pitch", {
 "startup_name": arguments.get("startup_name", ""),
 "product": arguments.get("product", ""),
 "tagline": arguments.get("tagline", ""),
 "problem": arguments.get("problem", ""),
 "solution": arguments.get("solution", ""),
 "market": arguments.get("market", ""),
 "traction": arguments.get("traction", ""),
 "ask": arguments.get("ask", ""),
 })
 return _text(data.get("markdown") or data)

 elif name == "slides__export_pptx":
 data = await _post("/slides/export", {
 "markdown": arguments.get("markdown", ""),
 "output_path": arguments.get("output_path", ""),
 })
 return _text(data.get("path") or data)

 elif name == "slides__generate_infographic":
 data = await _post("/slides/infographic", {
 "title": arguments.get("title", ""),
 "data": arguments.get("data", {}),
 "chart_type": arguments.get("chart_type", "bar"),
 "theme": arguments.get("theme", "default"),
 })
 return _text(data.get("markdown") or data)

 # ── Document & Content Tools ───────────────────────────────────────────
 elif name == "docs__generate_readme":
 data = await _post("/docs/readme", {
 "project": arguments.get("project", "My Project"),
 "description": arguments.get("description", ""),
 "features": arguments.get("features", []),
 "installation": arguments.get("installation", ""),
 "usage": arguments.get("usage", ""),
 "license": arguments.get("license", "MIT"),
 })
 return _text(data.get("markdown") or data)

 elif name == "docs__generate_api_docs":
 data = await _post("/docs/api", {
 "title": arguments.get("title", ""),
 "description": arguments.get("description", ""),
 "version": arguments.get("version", "1.0.0"),
 "endpoints": arguments.get("endpoints", []),
 "servers": arguments.get("servers", []),
 })
 return _text(data.get("yaml") or data)

 elif name == "docs__generate_technical_spec":
 data = await _post("/docs/spec", {
 "project": arguments.get("project", ""),
 "overview": arguments.get("overview", ""),
 "requirements": arguments.get("requirements", []),
 "architecture": arguments.get("architecture", ""),
 "technologies": arguments.get("technologies", []),
 "timeline": arguments.get("timeline", ""),
 })
 return _text(data.get("markdown") or data)

 elif name == "docs__generate_user_guide":
 data = await _post("/docs/guide", {
 "product": arguments.get("product", ""),
 "sections": arguments.get("sections", ["Getting Started", "Usage", "Troubleshooting"]),
 "audience": arguments.get("audience", "beginner"),
 })
 return _text(data.get("markdown") or data)

 elif name == "docs__generate_changelog":
 data = await _post("/docs/changelog", {
 "project": arguments.get("project", ""),
 "version": arguments.get("version", "1.0.0"),
 "changes": arguments.get("changes", {}),
 "date": arguments.get("date", ""),
 })
 return _text(data.get("markdown") or data)

 else:
 return _text({"error": f"Unknown tool: {name}"})

 except httpx.HTTPStatusError as e:
 return _text({"error": f"HTTP {e.response.status_code}: {e.response.text[:500]}"})
 except Exception as e:
 return _text({"error": str(e)})


# ── Entry point ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
 print(f"[Prosper MCP Server] Connecting to {BASE_URL}", file=sys.stderr)
 asyncio.run(stdio_server(server))
