"""
core/mcp_tool_bridge.py — Agentic Tool-Calling Loop (MCP ↔ LLM)
================================================================
Prosper v5.5 — MCP Client (full native)

Wraps the core llm_call() with a multi-turn tool-calling loop that:

  1. Injects all connected MCP tools as OpenAI function definitions
  2. Calls the LLM with the prompt + tools
  3. If the model responds with tool_calls → routes each call to the correct
     MCP server via the registry
  4. Appends tool results and calls the LLM again
  5. Repeats until the model produces a plain text response (no tool_calls)
     or MAX_TOOL_ROUNDS is exceeded

Works with any OpenAI-compatible provider (puter, groq, gemini, openrouter, etc.).

Public API
----------
    result = await tool_call_loop(prompt, mode="think", extra_tools=[...])
    result = await quick_tool_call(tool_name, args)   ← one-shot MCP call
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Optional

import httpx

from core.mcp_registry import get_registry
from core import cost_router, prompt_compressor

logger = logging.getLogger("prosper.mcp_bridge")

MAX_TOOL_ROUNDS = int(os.getenv("PROSPER_MCP_MAX_ROUNDS", "8"))
TIMEOUT        = int(os.getenv("LLM_TIMEOUT", "180"))


async def _raw_llm_with_tools(
    messages: list[dict],
    tools:    list[dict],
    mode:     str = "default",
    temperature: Optional[float] = None,
    max_tokens:  Optional[int]   = None,
) -> dict[str, Any]:
    """
    Low-level: call a provider with tool definitions, return the raw choice dict.
    Uses the same provider fallback chain as core/llm.py.
    """
    from core.llm import MODE_ROUTING, _auth_headers

    route = MODE_ROUTING.get(mode, MODE_ROUTING["default"])
    temp  = temperature if temperature is not None else route["temp"]
    tok   = max_tokens  if max_tokens  is not None else route["max"]

    attempt_list = cost_router.build_attempt_list(mode, 0.0)  # prompt_tokens default 0 → offer low-context too
    # This bridge speaks OpenAI tool calls only: a custom provider set to the Anthropic protocol is left out here.
    from core import custom_providers
    attempt_list = [a for a in attempt_list if custom_providers.protocol_of(a[0]) != "anthropic"]

    for provider, base_url, model, keys in attempt_list:
        for key in keys:
            payload: dict[str, Any] = {
                "model":       model,
                "messages":    messages,
                "temperature": temp,
                "max_tokens":  tok,
            }
            if tools:
                payload["tools"]       = tools
                payload["tool_choice"] = "auto"

            try:
                async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                    resp = await client.post(
                        f"{base_url}/chat/completions",
                        headers=_auth_headers(key),
                        json=payload,
                    )
                    resp.raise_for_status()
                    data = resp.json()

                if isinstance(data, dict) and data.get("success") is False:
                    raise RuntimeError(data.get("error", {}).get("message", "puter error"))

                return data["choices"][0]

            except Exception as e:
                logger.warning(f"[MCP-Bridge] {provider}:{model} failed: {e}")
                continue

    raise RuntimeError("All LLM providers failed in tool-call loop")


async def tool_call_loop(
    prompt:      str,
    system:      Optional[str]        = None,
    mode:        str                  = "default",
    temperature: Optional[float]      = None,
    max_tokens:  Optional[int]        = None,
    extra_tools: list[dict[str, Any]] = [],
    job_id:      Optional[str]        = None,
) -> str:
    """
    Main entry point. Runs the full multi-turn tool-calling loop.
    Returns the final text response from the LLM.

    extra_tools — additional tool defs to inject alongside MCP tools
                  (OpenAI function format: [{"type":"function","function":{...}}])
    """
    from core.llm import SYSTEM_PROMPT

    registry = get_registry()

    # Merge MCP tools + caller-supplied extra tools
    mcp_tools = registry.tools_as_openai_functions()
    all_tools  = mcp_tools + extra_tools

    if not all_tools:
        # No tools available → plain llm_call
        from core.llm import llm_call
        return await llm_call(prompt, system=system, mode=mode,
                              temperature=temperature, max_tokens=max_tokens,
                              job_id=job_id)

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system or SYSTEM_PROMPT},
        {"role": "user",   "content": prompt},
    ]
    messages = prompt_compressor.compress(messages)

    for round_num in range(MAX_TOOL_ROUNDS):
        choice = await _raw_llm_with_tools(messages, all_tools, mode, temperature, max_tokens)
        message = choice.get("message", {})
        finish  = choice.get("finish_reason", "stop")

        # ── Model is done (no tool calls) ──────────────────────────────────────
        if finish != "tool_calls" or not message.get("tool_calls"):
            content = message.get("content") or ""
            if isinstance(content, list):
                content = " ".join(p.get("text", "") for p in content if isinstance(p, dict))
            logger.debug(f"[MCP-Bridge] Loop finished after {round_num+1} round(s)")
            return content

        # ── Process tool calls ─────────────────────────────────────────────────
        tool_calls = message["tool_calls"]
        messages.append({"role": "assistant", "content": None, "tool_calls": tool_calls})

        for tc in tool_calls:
            fn   = tc.get("function", {})
            name = fn.get("name", "")
            try:
                args = json.loads(fn.get("arguments", "{}"))
            except json.JSONDecodeError:
                args = {}

            logger.info(f"[MCP-Bridge] Calling tool: {name}({json.dumps(args)[:120]})")

            if registry.get_tool(name):
                result_str = await registry.call_tool(name, args)
            else:
                result_str = json.dumps({"error": f"Unknown tool: {name}"})

            messages.append({
                "role":         "tool",
                "tool_call_id": tc.get("id", ""),
                "content":      result_str,
            })
            logger.debug(f"[MCP-Bridge] Tool result: {result_str[:200]}")

    # Exceeded max rounds — return last message content or a fallback
    last_msg = messages[-1].get("content", "")
    if not last_msg:
        # Extract from the last assistant message
        for m in reversed(messages):
            if m.get("role") == "assistant" and m.get("content"):
                return m["content"]
    return last_msg or "[MCP tool loop exhausted max rounds]"


async def quick_tool_call(tool_name: str, args: dict[str, Any]) -> str:
    """
    One-shot: call a single MCP tool directly without involving the LLM.
    Useful for pipeline steps that know exactly which tool they need.
    Returns the raw text result.
    """
    registry = get_registry()
    if not registry.is_connected(tool_name.split("__")[0]):
        return json.dumps({"error": f"Server for '{tool_name}' not connected"})
    return await registry.call_tool(tool_name, args)


async def fetch_url(url: str, max_length: int = 8000) -> str:
    """
    Convenience: fetch a URL via the 'fetch' MCP server.
    Falls back to httpx if fetch server not connected.
    """
    registry = get_registry()
    if registry.is_connected("fetch"):
        result = await registry.call_tool("fetch__fetch", {"url": url, "max_length": max_length})
        return result
    # Direct fallback
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            r = await client.get(url, headers={"User-Agent": "Prosper/5.5"})
            return r.text[:max_length]
    except Exception as e:
        return f"[fetch error: {e}]"


async def read_file(path: str) -> str:
    """
    Convenience: read a file via the 'filesystem' MCP server.
    Falls back to direct disk read if filesystem server not connected.
    """
    registry = get_registry()
    if registry.is_connected("filesystem"):
        return await registry.call_tool("filesystem__read_file", {"path": path})
    try:
        from pathlib import Path
        return Path(path).read_text(errors="replace")
    except Exception as e:
        return f"[read_file error: {e}]"


async def write_file(path: str, content: str) -> str:
    """
    Convenience: write a file via the 'filesystem' MCP server.
    Falls back to direct disk write if filesystem server not connected.
    """
    registry = get_registry()
    if registry.is_connected("filesystem"):
        return await registry.call_tool("filesystem__write_file", {"path": path, "content": content})
    try:
        from pathlib import Path
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return json.dumps({"ok": True, "path": path})
    except Exception as e:
        return f"[write_file error: {e}]"


async def search_web(query: str) -> str:
    """
    Convenience: search the web via the 'fetch' MCP server (DuckDuckGo lite).
    """
    url = f"https://lite.duckduckgo.com/lite/?q={query.replace(' ', '+')}"
    return await fetch_url(url, max_length=4000)
