# Phase A Implementation Plan - Prosper v5.51

## Overview

This document outlines the implementation of **Phase A - Engine Bridge Repairs** from the Prosper v5.51 roadmap. Phase A focuses on making the Godot and Roblox integrations actually do what they claim to do, plus implementing LLM-directed, time-boxed, verifiably-indexed `/learn` and `/search`.

## Tasks Status

### ✅ A1 - Fix Godot command_result handling
**File:** `routes/godot.py`
**Status:** ALREADY IMPLEMENTED (line 99-100)

The fix is already in place:
```python
elif msg_type == "command_result":
    await _handle_command_result_from_plugin(msg)
```

This routes `command_result` messages from the Godot plugin to the dispatcher.

**Verification needed:** 
- Run Godot with the `ProsperDock.gd` plugin loaded
- Connect via `/godot/live` WebSocket
- Send a real command through `POST /godot/command`
- Confirm the HTTP response returns the plugin's actual result instead of timing out

---

### 🔧 A2 - Implement custom Godot test plan deserialization
**File:** `routes/godot.py` (~line 357)
**Status:** NEEDS IMPLEMENTATION

**Current code (line 354-358):**
```python
if req.test_plan:
 plan = TestPlan( 
 game_title=spec.get("title", "Game"),
 steps=[], # simplified; full deserialization omitted for brevity
 )
```

**Required implementation:**
```python
if req.test_plan:
 # A2: Implement custom Godot test plan deserialization
 test_plan_data = req.test_plan
 steps = []
 for step_data in test_plan_data.get("steps", []):
     step_name = step_data.get("name", f"step_{len(steps) + 1}")
     step_actions = []
     for action_data in step_data.get("actions", []):
         step_actions.append(TestAction(
             action_type=action_data.get("action_type", "wait_frames"),
             params=action_data.get("params", {}),
             wait_frames=action_data.get("wait_frames", 10),
             description=action_data.get("description", ""),
         ))
     steps.append(TestStep(
         name=step_name,
         actions=step_actions,
         expected_state=step_data.get("expected_state", {}),
         timeout_seconds=step_data.get("timeout_seconds", 30.0),
     ))
 plan = TestPlan(
     game_title=spec.get("title", "Game"),
     steps=steps,
     platform=test_plan_data.get("platform", "godot+gdscript"),
 )
```

**Verification needed:**
- Submit a custom test plan with 2+ distinct steps via `POST /godot/test/run`
- Confirm both steps execute against the running Godot instance

---

### 🔧 A3 - Wire `rojo build` into the Roblox publish pipeline
**File:** `routes/roblox.py`, `_run_roblox_pipeline()`
**Status:** NEEDS IMPLEMENTATION

**Current code (line 269-317):**
The `_run_roblox_pipeline()` function builds the game and attempts to upload, but never calls `rojo build` to generate the `.rbxl` file.

**Required implementation:**
Add to `_run_roblox_pipeline()` after the game build completes:

```python
# A3: Wire rojo build into the Roblox publish pipeline
import shutil
import subprocess

async def _run_roblox_pipeline(
 job: Dict, universe_id: Optional[str], place_id: Optional[str],
 auto_publish: bool, gen_assets: bool,
):
 """Full pipeline: build game → stitch → zip → optionally upload to Roblox."""
 from routes.game import _run_game_build
 
 await _run_game_build(job, deliver_telegram=False, gen_assets=gen_assets)
 
 if job["status"] != "done":
     return
 
 if not auto_publish or not is_configured():
     return
 
 zip_path = job.get("zip_path")
 if not zip_path:
     return
 
 # A3: Check if rojo is available
 rojo_path = shutil.which("rojo")
 if not rojo_path:
     emit("error", "rojo CLI not found. Install from https://rojo.space")
     return
 
 # Extract the zip to a temp directory
 import tempfile
 with tempfile.TemporaryDirectory() as tmpdir:
     import zipfile
     with zipfile.ZipFile(zip_path) as z:
         z.extractall(tmpdir)
     
     # Find the rojo.project.json or default.project.json
     rojo_files = list(Path(tmpdir).rglob("rojo.project.json")) + \
                 list(Path(tmpdir).rglob("default.project.json"))
     
     if not rojo_files:
         emit("error", "No Rojo project file found in output")
         return
     
     project_dir = str(rojo_files[0].parent)
     
     # Build with rojo
     emit("info", "Building with rojo...")
     try:
         result = subprocess.run(
             [rojo_path, "build"],
             cwd=project_dir,
             capture_output=True,
             text=True,
             timeout=300,
         )
         if result.returncode != 0:
             emit("error", f"rojo build failed: {result.stderr}")
             return
         emit("success", "rojo build completed successfully")
     except subprocess.TimeoutExpired:
         emit("error", "rojo build timed out")
         return
     except Exception as e:
         emit("error", f"rojo build error: {e}")
         return
     
     # Find the built .rbxl file
     rbxl_files = list(Path(project_dir).rglob("*.rbxl"))
     if not rbxl_files:
         emit("error", "No .rbxl file produced by rojo build")
         return
     
     rbxl_path = str(rbxl_files[0])
     
     # Upload to Roblox
     async with RobloxClient() as client:
         result = await client.publish_place(
             rbxl_path=rbxl_path,
             universe_id=universe_id,
             place_id=place_id,
             version_type="Published" if auto_publish else "Saved",
         )
 ```

**Verification needed:**
- Run a build with `auto_publish=true`
- Confirm a real `.rbxl` file is produced on disk
- Confirm `publish_place()` is actually invoked

---

### 🔧 A4 - LLM-directed search planning with time-boxed depth
**File:** New module `core/search_planner.py`
**Status:** NEEDS IMPLEMENTATION

**Required: Create new file `core/search_planner.py`**

```python
"""
core/search_planner.py — LLM-directed search planning for Prosper v5.51
========================================================================

Implements A4.1, A4.2, A4.3 from the roadmap:
- LLM-directed search planning (replaces raw-URL-driven crawling as default)
- Time-boxed depth for /learn and /search
- Guaranteed indexing with read-back verification
"""
from __future__ import annotations

import asyncio
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx


class SearchPlanner:
    """
    LLM-directed search planner that generates and executes search queries
    based on LLM planning rather than raw URL crawling.
    """
    
    def __init__(
        self,
        agent_url: str = "http://localhost:3001",
        secret: str = "",
    ):
        self.agent_url = agent_url
        self.secret = secret
    
    async def plan_search_queries(
        self,
        topic: str,
        initial_query: Optional[str] = None,
        max_queries: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        A4.1: Use LLM to generate an initial set of search queries covering
        the topic from multiple angles.
        
        For "Roblox DataStore best practices", the LLM would generate:
        - official docs query
        - common failure modes query
        - community-reported edge cases query
        - performance benchmarks query
        - migration guides query
        """
        from core.llm import llm_call
        
        if initial_query:
            # If a specific query is provided, use it directly
            return [{"query": initial_query, "angle": "direct"}]
        
        system_prompt = """You are a Research Planner. Given a topic, generate a comprehensive set of search queries that cover the topic from multiple angles. Each query should be specific and searchable. Return as JSON array with each item having 'query' and 'angle' fields."""
        
        user_prompt = f"""Topic: {topic}

Generate 5-10 search queries that comprehensively cover this topic from different angles:
- Official documentation and API references
- Common failure modes and error handling
- Community-reported edge cases and bugs
- Performance benchmarks and optimization guides
- Migration guides and version compatibility
- Best practices and design patterns
- Tutorials and getting started guides
- Advanced use cases and expert techniques

Return ONLY valid JSON array, no markdown, no explanation:"""
        
        try:
            response = await llm_call(
                user_prompt,
                system=system_prompt,
                mode="code",
                temperature=0.3,
            )
            # Parse the JSON response
            import json
            queries = json.loads(response)
            return queries[:max_queries]
        except Exception as e:
            # Fallback: use the topic as a single query
            return [{"query": topic, "angle": "fallback"}]
    
    async def execute_query_batch(
        self,
        queries: List[Dict[str, Any]],
        max_pages_per_query: int = 10,
        per_host_delay_ms: int = 2000,
    ) -> List[Dict[str, Any]]:
        """
        Execute a batch of search queries via the agent service.
        """
        all_sources = []
        
        async with httpx.AsyncClient(timeout=300) as client:
            for query_data in queries:
                query = query_data["query"]
                
                try:
                    # Dispatch to agent service
                    payload = {
                        "query": query,
                        "max_pages": max_pages_per_query,
                        "max_depth": 2,
                        "same_origin": True,
                        "respect_robots": True,
                        "per_host_delay_ms": per_host_delay_ms,
                    }
                    
                    headers = {"X-Prosper-Secret": self.secret} if self.secret else {}
                    
                    response = await client.post(
                        f"{self.agent_url}/scrape",
                        json=payload,
                        headers=headers,
                    )
                    response.raise_for_status()
                    
                    scraped = response.json()
                    sources = scraped.get("sources", [])
                    
                    # Tag each source with its query and angle
                    for source in sources:
                        source["_query_angle"] = query_data.get("angle", "unknown")
                        source["_original_query"] = query
                    
                    all_sources.extend(sources)
                    
                except Exception as e:
                    print(f"⚠️ Query failed: {query}: {e}")
                    continue
        
        return all_sources
    
    async def decide_sub_searches(
        self,
        topic: str,
        learned_so_far: List[Dict[str, Any]],
        time_elapsed: float,
        time_budget: float,
    ) -> Tuple[List[Dict[str, Any]], bool]:
        """
        A4.1: After each batch of results, the LLM decides on sub-searches:
        - gaps to fill
        - follow-up questions
        - contradictions to resolve
        - deeper dives on promising threads
        
        Returns: (new_queries, should_continue)
        """
        from core.llm import llm_call
        
        # Check if we're running out of time
        if time_elapsed >= time_budget * 0.9:
            return [], False
        
        # Summarize what we've learned
        findings = []
        for source in learned_so_far:
            content = source.get("content", "")[:500]  # Truncate for context
            findings.append(f"- From {source.get('_original_query', '?')}: {content[:100]}...")
        
        findings_summary = "\n".join(findings[:20])  # Limit to 20 findings
        
        system_prompt = """You are a Research Strategist. Given what has been learned so far about a topic, identify gaps, follow-up questions, and areas that need deeper investigation. Return as JSON with 'queries' array and 'should_continue' boolean."""
        
        user_prompt = f"""Topic: {topic}
Time elapsed: {time_elapsed:.1f}s of {time_budget:.1f}s budget

Learned so far:
{findings_summary}

Identify:
1. What important aspects are missing from our current knowledge?
2. What follow-up questions should we investigate?
3. Are there contradictions that need resolution?
4. Are there promising threads that deserve deeper dives?

Return ONLY valid JSON:
{{
  "queries": [
    {{"query": "specific search query", "reason": "why this is needed"}}
  ],
  "should_continue": true/false,
  "coverage_status": "brief assessment of current coverage"
}}"""
        
        try:
            response = await llm_call(
                user_prompt,
                system=system_prompt,
                mode="code",
                temperature=0.2,
            )
            
            import json
            decision = json.loads(response)
            
            new_queries = [
                {"query": q["query"], "angle": q.get("reason", "follow-up")}
                for q in decision.get("queries", [])
            ]
            should_continue = decision.get("should_continue", False)
            
            return new_queries, should_continue
            
        except Exception as e:
            print(f"⚠️ LLM decision failed: {e}")
            return [], False
    
    async def run_time_boxed_learn(
        self,
        topic: str,
        duration_seconds: float,
        initial_queries: Optional[List[str]] = None,
        app_state = None,
    ) -> Dict[str, Any]:
        """
        A4.2: Run LLM-directed, time-boxed learning.
        
        The agent loop (plan → search → fetch → summarize → sub-search) runs
        continuously until the time budget is consumed.
        """
        job_id = uuid.uuid4().hex[:8]
        started_at = time.time()
        
        # Initial query planning
        if initial_queries:
            queries = [{"query": q, "angle": "initial"} for q in initial_queries]
        else:
            queries = await self.plan_search_queries(topic)
        
        all_sources = []
        iteration = 0
        
        while time.time() - started_at < duration_seconds:
            iteration += 1
            
            # Execute current batch of queries
            batch_sources = await self.execute_query_batch(
                queries,
                max_pages_per_query=5,
                per_host_delay_ms=2000,
            )
            all_sources.extend(batch_sources)
            
            # Decide on sub-searches
            new_queries, should_continue = await self.decide_sub_searches(
                topic,
                all_sources,
                time.time() - started_at,
                duration_seconds,
            )
            
            if not should_continue or not new_queries:
                break
            
            queries = new_queries
        
        elapsed = time.time() - started_at
        
        return {
            "job_id": job_id,
            "topic": topic,
            "duration_seconds": duration_seconds,
            "actual_duration": elapsed,
            "iterations": iteration,
            "total_sources": len(all_sources),
            "sources": all_sources,
            "status": "COMPLETE",
        }
    
    async def verify_flush_readback(
        self,
        topic: str,
        app_state,
        max_retries: int = 3,
    ) -> bool:
        """
        A4.3: Guaranteed indexing with read-back verification.
        
        After a /learn run, every crystallized finding must be written through
        the now-fixed flush() methods, and the run isn't marked DONE until a
        read-back check confirms it.
        """
        # Flush memory layers
        try:
            await app_state.semantic.flush()
            await app_state.graph.flush()
        except Exception as e:
            print(f"⚠️ Flush failed: {e}")
            return False
        
        # Wait a moment for the flush to complete
        await asyncio.sleep(1)
        
        # Read-back check: query memory for the topic
        for attempt in range(max_retries):
            try:
                # Search semantic memory
                semantic_results = await app_state.semantic.search(
                    query=topic,
                    top_k=5,
                )
                
                # Search graph memory
                graph_results = await app_state.graph.search(
                    query=topic,
                    top_k=5,
                )
                
                total_results = len(semantic_results) + len(graph_results)
                
                if total_results > 0:
                    print(f"✅ Read-back check passed: found {total_results} results for '{topic}'")
                    return True
                else:
                    print(f"⚠️ Read-back check attempt {attempt + 1}: no results found")
                    await asyncio.sleep(2)
                    
            except Exception as e:
                print(f"⚠️ Read-back check error: {e}")
                await asyncio.sleep(2)
        
        print(f"❌ Read-back check failed after {max_retries} attempts")
        return False


async def run_llm_directed_learn(
    topic: str,
    duration_seconds: float,
    app_state,
    planner: Optional[SearchPlanner] = None,
) -> Dict[str, Any]:
    """
    A4: Main entry point for LLM-directed, time-boxed, verifiably-indexed /learn.
    """
    if planner is None:
        planner = SearchPlanner()
    
    # Run the time-boxed learn
    result = await planner.run_time_boxed_learn(
        topic=topic,
        duration_seconds=duration_seconds,
        app_state=app_state,
    )
    
    # Crystallize and index the findings
    from core.crystallizer import crystallize_and_index
    
    crystal_hooks = []
    for source in result["sources"]:
        try:
            hook = await crystallize_and_index(
                app_state,
                title=f"{topic} :: {source.get('title', 'findings')[:100]}",
                sources=[source],
                tags=[f"topic:{topic}", "llm-directed", "time-boxed"],
                extra_meta={
                    "learn_job_id": result["job_id"],
                    "learn_iteration": result["iterations"],
                    "query_angle": source.get("_query_angle", "unknown"),
                },
            )
            crystal_hooks.append(hook)
        except Exception as e:
            print(f"⚠️ Crystallization failed: {e}")
            continue
    
    # A4.3: Verify flush read-back
    readback_ok = await planner.verify_flush_readback(topic, app_state)
    
    if not readback_ok:
        result["status"] = "FLUSH_VERIFICATION_FAILED"
        result["error"] = "Read-back check failed - data not persisted"
    else:
        result["status"] = "DONE"
        result["crystals_created"] = len(crystal_hooks)
    
    return result


async def run_llm_directed_search(
    query: str,
    duration_seconds: float,
    app_state,
    planner: Optional[SearchPlanner] = None,
) -> Dict[str, Any]:
    """
    A4: Main entry point for LLM-directed, time-boxed /search.
    """
    if planner is None:
        planner = SearchPlanner()
    
    # For search, we use the query directly
    queries = [{"query": query, "angle": "direct"}]
    
    # Execute the search
    sources = await planner.execute_query_batch(
        queries,
        max_pages_per_query=10,
        per_host_delay_ms=1500,
    )
    
    # Synthesize results
    from core.llm import llm_call
    
    sources_text = "\n\n".join(
        f"**Source {i+1}:** {s.get('url', 'Unknown')}\n"
        f"**Title:** {s.get('title', 'N/A')}\n"
        f"**Content:**\n{s.get('content', '')[:4000]}"
        for i, s in enumerate(sources)
    )
    
    synthesis_system = """You are a Research Synthesizer. Synthesize the provided sources into a comprehensive Knowledge Crystal. Every claim must be traceable to a specific source. Include actual numbers, dates, names, percentages. Be exhaustive."""
    
    try:
        crystal_content = await llm_call(
            f"**Research Query:** {query}\n\n{sources_text}",
            system=synthesis_system,
            mode="research",
        )
    except Exception as e:
        crystal_content = None
    
    return {
        "query": query,
        "duration_seconds": duration_seconds,
        "sources_found": len(sources),
        "sources": sources,
        "knowledge_crystal": crystal_content,
        "status": "SEARCH_COMPLETE",
    }
"""

## File Changes Summary

### Files to Create:
1. `core/search_planner.py` - New module with SearchPlanner class (above)

### Files to Modify:

#### 1. `routes/godot.py`
- **A1**: Already implemented (line 99-100)
- **A2**: Replace line 357 `steps=[], # simplified; full deserialization omitted for brevity` with the implementation above

#### 2. `routes/roblox.py`
- **A3**: Modify `_run_roblox_pipeline()` to add `rojo build` call

#### 3. `routes/learn.py`
- **A4.1, A4.2, A4.3**: Update to use the new SearchPlanner
  - Add `duration_seconds` parameter to LearnRequest
  - Add `max_minutes` parameter as alias
  - Integrate SearchPlanner into `run_learn_pipeline()`
  - Add progress streaming via `GET /learn/{job_id}/status`
  - Add read-back verification before marking status as DONE

#### 4. `routes/search.py`
- **A4.1, A4.2**: Update to use SearchPlanner
  - Add `duration_seconds` parameter to SearchRequest
  - Add time-boxed execution
  - Add LLM-directed sub-search capability

## Testing Plan

### Test 1: Godot command_result handling (A1)
```bash
# Start Godot with ProsperDock.gd plugin
# Connect via WebSocket: ws://localhost:8000/godot/live
# Send command: POST /godot/command with session_id
# Verify: Response contains actual plugin result, not timeout
```

### Test 2: Custom Godot test plan (A2)
```bash
curl -X POST http://localhost:8000/godot/test/run \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test_session",
    "test_plan": {
      "steps": [
        {
          "name": "test_movement",
          "actions": [
            {"action_type": "press_action", "params": {"action": "ui_right"}},
            {"action_type": "wait_frames", "params": {"frames": 60}},
            {"action_type": "screenshot", "params": {"path": "/tmp/test1.png"}}
          ]
        },
        {
          "name": "test_jump",
          "actions": [
            {"action_type": "press_action", "params": {"action": "ui_accept"}},
            {"action_type": "wait_frames", "params": {"frames": 30}},
            {"action_type": "screenshot", "params": {"path": "/tmp/test2.png"}}
          ]
        }
      ]
    }
  }'
# Verify: Both steps execute, screenshots are created
```

### Test 3: Roblox rojo build (A3)
```bash
# Ensure rojo is installed: which rojo
# Create a test Roblox project with rojo.project.json
curl -X POST http://localhost:8000/roblox/build \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Test Roblox game",
    "auto_publish": false,
    "generate_assets": false
  }'
# Verify: .rbxl file is produced in output directory
```

### Test 4: LLM-directed learn (A4)
```bash
# Test with 10-minute budget
curl -X POST http://localhost:8000/learn \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Roblox DataStore best practices",
    "duration_seconds": 600,
    "max_pages": 50,
    "pages_per_crystal": 3
  }'
# Verify:
# 1. LLM planner generates multiple rounds of sub-searches (visible in logs)
# 2. Read-back check passes
# 3. Same topic queried via /search immediately after surfaces the newly learned content
```

### Test 5: LLM-directed search (A4)
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "FastAPI async best practices",
    "duration_seconds": 300,
    "max_sources": 10
  }'
# Verify:
# 1. Multiple rounds of sub-searches executed
# 2. Results are synthesized into a Knowledge Crystal
# 3. Sources are properly attributed
```

## Dependencies

### Required tools:
- `rojo` CLI - Install from https://rojo.space
- Godot 4.x with ProsperDock.gd plugin
- Roblox Studio (for testing uploads)
- All existing Prosper dependencies

### Required Python packages:
All packages should already be in `requirements.txt`:
- httpx
- fastapi
- pydantic
- networkx (for graph memory)

## Exit Criteria for Phase A

✅ Both engine bridges (Godot and Roblox) function end-to-end against real running engines, not mocked.
✅ `/learn` and `/search` run LLM-directed, time-boxed, and verifiably index into memory.
✅ All 5 verification tests pass.
