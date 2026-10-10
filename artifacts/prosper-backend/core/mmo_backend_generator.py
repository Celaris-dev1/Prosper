"""
core/mmo_backend_generator.py
==============================
Generates a complete multi-service backend scaffold from a GDDBuildSpec.
Each service gets: FastAPI app, Pydantic models, DB setup, WebSocket handlers,
inter-service HTTP client, Dockerfile, and requirements.txt.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import httpx

from core.gdd_parser import GDDBuildSpec, ServerService
from core.game_genre_profile import GameGenreProfile


# -- Code cleaning utilities --------------------------------------------------------

def _clean_code(content: str, language: str = "python") -> str:
    """
    Clean LLM output by removing markdown fences, JSON wrappers, and other non-code content.
    Returns only the raw code content.
    """
    if not content:
        return content

    # Remove markdown code fences (```python or ```)
    content = re.sub(r'^```\w*\n', '', content, flags=re.MULTILINE)
    content = re.sub(r'^```\n', '', content, flags=re.MULTILINE)
    content = re.sub(r'\n```$', '', content, flags=re.MULTILINE)
    content = re.sub(r'```\w*$', '', content, flags=re.MULTILINE)

    # Remove leading/trailing whitespace
    content = content.strip()

    # Try to unwrap single-key JSON object responses
    # Pattern: {"code": "..."} or {"content": "..."} or {"output": "..."}
    json_patterns = [
        r'^\s*\{\s*["\']code["\']\s*:\s*["\'](.+?)["\']\s*\}\s*$',
        r'^\s*\{\s*["\']content["\']\s*:\s*["\'](.+?)["\']\s*\}\s*$',
        r'^\s*\{\s*["\']output["\']\s*:\s*["\'](.+?)["\']\s*\}\s*$',
        r'^\s*\{\s*["\']text["\']\s*:\s*["\'](.+?)["\']\s*\}\s*$',
    ]

    for pattern in json_patterns:
        match = re.match(pattern, content, re.DOTALL)
        if match:
            content = match.group(1)
            break

    # Try to parse as JSON and extract content if it's a JSON string
    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict):
            # Extract common keys that might contain the actual code
            for key in ['code', 'content', 'output', 'text', 'result', 'response']:
                if key in parsed:
                    if isinstance(parsed[key], str):
                        content = parsed[key]
                        break
                    elif isinstance(parsed[key], dict):
                        # If it's nested, try to get the first string value
                        for v in parsed[key].values():
                            if isinstance(v, str):
                                content = v
                                break
        elif isinstance(parsed, str):
            content = parsed
    except (json.JSONDecodeError, ValueError):
        pass

    # Remove leading/trailing whitespace again after processing
    content = content.strip()

    return content


def _validate_syntax(content: str, language: str = "python") -> Tuple[bool, str]:
    """
    Validate that generated code has valid syntax.
    Returns (is_valid, error_message)
    """
    if not content:
        return False, "Empty content"

    if language == "python":
        try:
            ast.parse(content)
            return True, ""
        except SyntaxError as e:
            return False, f"Python syntax error: {e}"
    elif language in ("javascript", "js", "typescript", "ts"):
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix=f'.{language}', delete=False) as f:
                f.write(content)
                temp_path = f.name

            result = subprocess.run(
                ['node', '--check', temp_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            os.unlink(temp_path)

            if result.returncode == 0:
                return True, ""
            else:
                return False, f"JavaScript syntax error: {result.stderr}"
        except Exception as e:
            return False, f"Validation error: {e}"
    else:
        # For other languages, just do basic checks
        return True, ""


# -- LLM call -------------------------------------------------------------------------

def _llm(system: str, user: str, max_tokens: int = 6000) -> str:
    url = os.getenv("PUTER_BASE", "http://localhost:3099/v1") + "/chat/completions"
    secret = os.getenv("PROSPER_SECRET_KEY", "")
    payload = {
        "model": "gpt-5.4-nano",
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    try:
        r = httpx.post(url, json=payload,
                       headers={"X-Prosper-Secret": secret} if secret else {},
                       timeout=120)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"# LLM error: {e}\n"


# -- Output types -------------------------------------------------------------------

@dataclass
class ServiceFiles:
    service_name: str
    files: Dict[str, str] = field(default_factory=dict)

    def add(self, path: str, content: str):
        self.files[path] = content


@dataclass
class BackendOutput:
    services: List[ServiceFiles] = field(default_factory=list)
    docker_compose: str = ""
    env_example: str = ""
    readme: str = ""
    syntax_errors: List[Dict[str, str]] = field(default_factory=list)

    def all_files(self) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for svc in self.services:
            for path, content in svc.files.items():
                out[f"backend/{svc.service_name}/{path}"] = content
        out["docker-compose.yml"] = self.docker_compose
        out[".env.example"] = self.env_example
        out["README.md"] = self.readme
        return out


# -- Static templates ---------------------------------------------------------------

def _dockerfile(service_name: str) -> str:
    return f"""FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
"""


def _requirements(extra: List[str] | None = None) -> str:
    base = [
        "fastapi>=0.104.0",
        "uvicorn[standard]>=0.24.0",
        "pydantic>=2.6",
        "httpx>=0.27",
        "python-dotenv>=1.0",
        "websockets>=12.0",
    ]
    if extra:
        base.extend(extra)
    return "\n".join(base) + "\n"


def _inter_service_client(services: List[ServerService], own_name: str) -> str:
    peers = [s for s in services if s.name != own_name]
    lines = [
        '"""Inter-service HTTP client — auto-generated."""',
        "import os, httpx",
        "",
    ]
    for peer in peers:
        var = peer.name.upper().replace("-", "_")
        lines.append(f'{var}_URL = os.getenv("{var}_URL", "http://{peer.name}:8000")')
    lines += ["", "SECRET = os.getenv('PROSPER_SECRET_KEY', '')",
              "_headers = lambda: {'X-Prosper-Secret': SECRET}", ""]
    for peer in peers:
        var = peer.name.upper().replace("-", "_")
        fn = peer.name.replace("-", "_")
        lines += [
            f"async def call_{fn}(path: str, payload: dict) -> dict:",
            f" async with httpx.AsyncClient() as c:",
            f"  r = await c.post(f'{{{var}_URL}}{{path}}', json=payload, headers=_headers(), timeout=30)",
            f"  return r.json()",
            "",
        ]
    return "\n".join(lines)


def _docker_compose(services: List[ServerService], spec: GDDBuildSpec) -> str:
    lines = ["version: '3.9'", "services:"]
    for i, svc in enumerate(services):
        port = 8001 + i
        db = svc.db_type.lower()
        lines += [
            f" {svc.name}:",
            f"  build: ./backend/{svc.name}",
            f"  ports:",
            f"  - '{port}:{port}'",
            f"  environment:",
            f"  - PROSPER_SECRET_KEY=${{PROSPER_SECRET_KEY}}",
        ]
        for other in services:
            if other.name != svc.name:
                var = other.name.upper().replace("-", "_")
                lines.append(f"  - {var}_URL=http://{other.name}:8000")
        if db in ("postgresql", "postgres"):
            lines.append(f"  depends_on: [postgres]")
        elif db == "mongodb":
            lines.append(f"  depends_on: [mongo]")
        lines.append(f"  restart: unless-stopped")
    # DB services
    dbs = {s.db_type.lower() for s in services}
    if "postgresql" in dbs or "postgres" in dbs:
        lines += [
            " postgres:",
            "  image: postgres:16-alpine",
            "  environment:",
            "   POSTGRES_DB: game",
            "   POSTGRES_USER: game",
            "   POSTGRES_PASSWORD: ${DB_PASSWORD:-game}",
            "  volumes: ['postgres_data:/var/lib/postgresql/data']",
        ]
    if "mongodb" in dbs or "mongo" in dbs:
        lines += [
            " mongo:",
            "  image: mongo:7",
            "  volumes: ['mongo_data:/data/db']",
        ]
    lines += [
        " redis:",
        "  image: redis:7-alpine",
        "volumes:",
        " postgres_data:",
        " mongo_data:",
    ]
    return "\n".join(lines) + "\n"


def _env_example(services: List[ServerService]) -> str:
    lines = [
        "PROSPER_SECRET_KEY=change-me",
        "DB_PASSWORD=change-me",
        "",
    ]
    for svc in services:
        var = svc.name.upper().replace("-", "_")
        lines.append(f"{var}_URL=http://localhost:{svc.port}")
    return "\n".join(lines) + "\n"


def _readme(spec: GDDBuildSpec) -> str:
    service_list = "\n".join(
        f"- **{s.name}** (port {s.port}) — {', '.join(s.responsibilities[:3]) or 'core service'}"
        for s in spec.server_services
    )
    return f"""# {spec.title} -- Backend

Generated by Prosper MMO Backend Generator.

## Services

{service_list}

## Quick Start

```bash
cp .env.example .env
# Edit .env with real secrets
docker-compose up -d
```

## Architecture

Genre: **{spec.genre}**
Max Players: {spec.max_players}
Tick Rate: {spec.tick_rate_ms}ms
WebSocket: {'yes' if spec.uses_websocket else 'no'}
"""


# -- LLM-generated service code ---------------------------------------------------

_SYS_PROMPT = """You are an expert backend engineer.
Generate complete, working Python FastAPI code.
Include all imports. Use async/await throughout.
Return only code, no markdown fences.

CRITICAL RULES:
- Every variable used MUST be defined before use in the generated code
- No undefined variables (e.g., 'prompt', 'context', 'data', 'responsibilities' without definition)
- The generated code must be SELF-CONTAINED - do not reference variables from the prompt
- All async functions must be properly awaited
- Use proper error handling with try/except
- Type hints recommended but not required
- DO NOT include any variable names from the prompt (like 'responsibilities', 'unit_context', etc.) in the generated code unless you explicitly define them"""


def _main_context(svc: ServerService, spec: GDDBuildSpec) -> Tuple[str, str, str]:
    responsibilities = ", ".join(svc.responsibilities) or "core game service"
    unit_context = ""
    if spec.ship_classes:
        unit_context = "Ship classes: " + ", ".join(
            f"{s.name}(hp={s.hp},shield={s.shield})" for s in spec.ship_classes[:4])
    formula_context = ""
    if spec.combat_formulas:
        formula_context = "Combat formulas: " + "; ".join(
            f"{f.name}={f.expression}" for f in spec.combat_formulas[:3])
    return responsibilities, unit_context, formula_context


def _models_context(spec: GDDBuildSpec) -> Tuple[str, str]:
    unit_info = ""
    if spec.ship_classes:
        unit_info = "\n".join(
            f" {s.name}: hp={s.hp}, shield={s.shield}, armor={s.armor}, speed={s.speed}"
            for s in spec.ship_classes
        )
    economy_info = ""
    if spec.economy_rules:
        economy_info = "\n".join(f" {r.name}={r.value} {r.unit}" for r in spec.economy_rules[:8])
    return unit_info, economy_info


def _gen_service_main(svc: ServerService, spec: GDDBuildSpec) -> str:
    responsibilities, unit_context, formula_context = _main_context(svc, spec)

    prompt = f"""Generate a complete FastAPI main.py for the '{svc.name}' service.

Game: {spec.title} ({spec.genre})
Service responsibilities: {responsibilities}
{unit_context}
{formula_context}

Requirements:
- FastAPI app with lifespan context manager
- CORS middleware (allow all origins for dev)
- Auth middleware checking X-Prosper-Secret header
- /health endpoint returning {{"status": "ok", "service": "{svc.name}"}}
- At least 3 domain-specific endpoints for the service's responsibilities
- WebSocket endpoint at /ws if this is the game_server or similar
- Pydantic request/response models for every endpoint
- Use async def for all handlers
- Include logging via Python logging module

CRITICAL: The generated code must be SELF-CONTAINED. Do NOT reference any variables from this prompt (like 'responsibilities', 'unit_context', 'formula_context', 'spec', 'svc', etc.) - they are only for YOUR understanding. Define all constants and variables inside the generated code itself.

HARDCODED VALUES YOU MUST USE IN THE GENERATED CODE:
- SERVICE_NAME = "{svc.name}"
- SERVICE_RESPONSIBILITIES = [{', '.join([f'"{r}"' for r in svc.responsibilities]) or '"core game service"'}]
- GENRE = "{spec.genre}"
- TITLE = "{spec.title}"
- UNIT_CLASSES = {unit_context if unit_context else "[]"}
- COMBAT_FORMULAS = {formula_context if formula_context else "{}"}"""

    raw = _llm(_SYS_PROMPT, prompt, max_tokens=8000)
    cleaned = _clean_code(raw, "python")
    return cleaned


def _gen_service_models(svc: ServerService, spec: GDDBuildSpec) -> str:
    unit_info, economy_info = _models_context(spec)

    prompt = f"""Generate Pydantic v2 models (models.py) for the '{svc.name}' service.

Game: {spec.title} ({spec.genre})
Service: {svc.name} -- {", ".join(svc.responsibilities)}

Unit classes from GDD:
{unit_info or " (generic units)"}

Economy rules from GDD:
{economy_info or " (standard economy)"}

Generate:
- Base model with id (UUID) and timestamps
- Domain models specific to this service's responsibilities
- Request/Response schemas for API endpoints
- A WebSocket event model with event_type discriminator if relevant
Include Config class with orm_mode/from_attributes = True.

CRITICAL: The generated code must be SELF-CONTAINED. Do NOT reference any variables from this prompt (like 'spec', 'svc', 'unit_info', 'economy_info', etc.) - they are only for YOUR understanding. Define all constants and data inside the generated code itself.

HARDCODED VALUES YOU MUST USE IN THE GENERATED CODE:
- SERVICE_NAME = "{svc.name}"
- SERVICE_RESPONSIBILITIES = [{', '.join([f'"{r}"' for r in svc.responsibilities]) or '"core game service"'}]
- GENRE = "{spec.genre}"
- TITLE = "{spec.title}"
- UNIT_CLASSES = {unit_info if unit_info else "[]"}
- ECONOMY_RULES = {economy_info if economy_info else "{}"}"""

    raw = _llm(_SYS_PROMPT, prompt, max_tokens=4000)
    cleaned = _clean_code(raw, "python")
    return cleaned


def _gen_websocket_handler(spec: GDDBuildSpec) -> str:
    formulas = "; ".join(f"{f.name}={f.expression}" for f in spec.combat_formulas[:2]) or "standard"
    prompt = f"""Generate a complete WebSocket handler module (ws_handler.py) for a {spec.genre} game server.

Game: {spec.title}
Combat formulas: {formulas}
Tick rate: {spec.tick_rate_ms}ms

Requirements:
- ConnectionManager class that tracks connected clients by player_id
- broadcast() and send_to() methods
- handle_message() dispatcher for event types
- Event types: player_join, player_leave, player_move, combat_action, chat_message, state_sync
- Server-side game loop running at {spec.tick_rate_ms}ms tick using asyncio
- Thread-safe state management with asyncio.Lock
- Graceful disconnect handling

CRITICAL: The generated code must be SELF-CONTAINED. Do NOT reference any variables from this prompt (like 'spec', 'formulas', 'spec.tick_rate_ms', etc.) - they are only for YOUR understanding. Define all constants and data inside the generated code itself.

HARDCODED VALUES YOU MUST USE IN THE GENERATED CODE:
- GENRE = "{spec.genre}"
- TITLE = "{spec.title}"
- TICK_RATE_MS = {spec.tick_rate_ms}
- COMBAT_FORMULAS = "{formulas}" """

    raw = _llm(_SYS_PROMPT, prompt, max_tokens=6000)
    cleaned = _clean_code(raw, "python")
    return cleaned


# -- Main generator function -------------------------------------------------------
async def _get_relevant_memory_context(spec: GDDBuildSpec, service_name: str, app_state=None) -> str:
    """
    B4.2: Query memory for relevant crystals and return formatted context.
    This ensures learned content is consulted during codegen.
    """
    if app_state is None:
        # If no app_state, return empty context (for standalone use)
        return ""
    
    topics = [
        f"{spec.genre} {service_name}",
        f"{spec.platform} {service_name}",
        service_name,
        spec.genre,
        spec.platform,
    ]
    context_parts = []
    
    try:
        # Query semantic memory
        for topic in topics:
            results = await app_state.semantic.search(topic, top_k=3)
            for r in results:
                if r.get("text"):
                    context_parts.append(f"Memory [{topic}]: {r['text'][:500]}")
                    if len(context_parts) >= 10:  # Limit context size
                        break
            if len(context_parts) >= 10:
                break
    except Exception as e:
        print(f"⚠️ Memory consultation warning: {e}")
    
    return "\n".join(context_parts) if context_parts else ""


def generate_backend(spec: GDDBuildSpec) -> BackendOutput:
    """
    Generate a complete multi-service backend from a GDDBuildSpec.
    Each service runs in parallel conceptually; files are returned as a dict.
    """
    output = BackendOutput()

    services = spec.server_services
    if not services:
        profile = spec.genre_profile
        if profile:
            port = 8001
            for name in profile.backend_services:
                services.append(ServerService(name=name, port=port))
                port += 1

    for svc in services:
        sf = ServiceFiles(service_name=svc.name)

        # Core files
        main_code = _gen_service_main(svc, spec)
        models_code = _gen_service_models(svc, spec)
        client_code = _inter_service_client(services, svc.name)
        docker_code = _dockerfile(svc.name)

        # Extra: DB-specific requirements
        extra_reqs = []
        if svc.db_type in ("postgresql", "postgres"):
            extra_reqs += ["asyncpg>=0.29", "sqlalchemy[asyncio]>=2.0", "alembic>=1.13"]
        elif svc.db_type in ("mongodb", "mongo"):
            extra_reqs += ["motor>=3.3", "beanie>=1.25"]
        elif svc.db_type == "sqlite":
            extra_reqs += ["aiosqlite>=0.19", "sqlalchemy[asyncio]>=2.0"]

        reqs = _requirements(extra_reqs)

        # Clean and validate each generated file
        cleaned_main = _clean_code(main_code, "python")
        is_valid, error = _validate_syntax(cleaned_main, "python")
        if not is_valid:
            output.syntax_errors.append({
                "file": f"{svc.name}/main.py",
                "error": error,
                "status": "FAILED_SYNTAX_CHECK"
            })
            # Retry once with correction prompt
            responsibilities, unit_context, formula_context = _main_context(svc, spec)
            main_prompt = f"""Generate a complete FastAPI main.py for the '{svc.name}' service.

Game: {spec.title} ({spec.genre})
Service responsibilities: {responsibilities}
{unit_context}
{formula_context}

Requirements:
- FastAPI app with lifespan context manager
- CORS middleware (allow all origins for dev)
- Auth middleware checking X-Prosper-Secret header
- /health endpoint returning {{"status": "ok", "service": "{svc.name}"}}
- At least 3 domain-specific endpoints for the service's responsibilities
- WebSocket endpoint at /ws if this is the game_server or similar
- Pydantic request/response models for every endpoint
- Use async def for all handlers
- Include logging via Python logging module

CRITICAL: The generated code must be SELF-CONTAINED. Do NOT reference any variables from this prompt (like 'responsibilities', 'unit_context', 'formula_context', 'spec', 'svc', etc.) - they are only for YOUR understanding. Define all constants and variables inside the generated code itself."""

            retry_prompt = f"""Your last output was not valid Python code. Fix all syntax errors.
            Return ONLY the raw file contents, no wrapper, no markdown fences.
            Original request: {main_prompt}"""
            retry_code = _llm(_SYS_PROMPT, retry_prompt, max_tokens=8000)
            cleaned_main = _clean_code(retry_code, "python")

        cleaned_models = _clean_code(models_code, "python")
        is_valid, error = _validate_syntax(cleaned_models, "python")
        if not is_valid:
            output.syntax_errors.append({
                "file": f"{svc.name}/models.py",
                "error": error,
                "status": "FAILED_SYNTAX_CHECK"
            })
            # Retry with correction
            unit_info, economy_info = _models_context(spec)
            models_prompt = f"""Generate Pydantic v2 models (models.py) for the '{svc.name}' service.

Game: {spec.title} ({spec.genre})
Service: {svc.name} -- {", ".join(svc.responsibilities)}

Unit classes from GDD:
{unit_info or " (generic units)"}

Economy rules from GDD:
{economy_info or " (standard economy)"}

Generate:
- Base model with id (UUID) and timestamps
- Domain models specific to this service's responsibilities
- Request/Response schemas for API endpoints
- A WebSocket event model with event_type discriminator if relevant
Include Config class with orm_mode/from_attributes = True.

CRITICAL: The generated code must be SELF-CONTAINED. Do NOT reference any variables from this prompt (like 'spec', 'svc', 'unit_info', 'economy_info', etc.) - they are only for YOUR understanding. Define all constants and data inside the generated code itself."""

            retry_prompt = f"""Your last output was not valid Python code. Fix all syntax errors.
            Return ONLY the raw file contents, no wrapper, no markdown fences.
            Original request: {models_prompt}"""
            retry_code = _llm(_SYS_PROMPT, retry_prompt, max_tokens=4000)
            cleaned_models = _clean_code(retry_code, "python")

        sf.add("main.py", cleaned_main)
        sf.add("models.py", cleaned_models)
        sf.add("client.py", client_code)
        sf.add("Dockerfile", docker_code)
        sf.add("requirements.txt", reqs)

        # Add WebSocket handler for game servers
        svc_lower = svc.name.lower()
        if any(kw in svc_lower for kw in ("game", "combat", "world", "realtime")):
            ws_code = _gen_websocket_handler(spec)
            cleaned_ws = _clean_code(ws_code, "python")
            is_valid, error = _validate_syntax(cleaned_ws, "python")
            if not is_valid:
                output.syntax_errors.append({
                    "file": f"{svc.name}/ws_handler.py",
                    "error": error,
                    "status": "FAILED_SYNTAX_CHECK"
                })
                # Retry with correction
                ws_prompt = f"""Generate a complete WebSocket handler module (ws_handler.py) for a {spec.genre} game server.

Game: {spec.title}
Combat formulas: {"; ".join(f"{f.name}={f.expression}" for f in spec.combat_formulas[:2]) or "standard"}
Tick rate: {spec.tick_rate_ms}ms

Requirements:
- ConnectionManager class that tracks connected clients by player_id
- broadcast() and send_to() methods
- handle_message() dispatcher for event types
- Event types: player_join, player_leave, player_move, combat_action, chat_message, state_sync
- Server-side game loop running at {spec.tick_rate_ms}ms tick using asyncio
- Thread-safe state management with asyncio.Lock
- Graceful disconnect handling"""

                retry_prompt = f"""Your last output was not valid Python code. Fix all syntax errors.
                Return ONLY the raw file contents, no wrapper, no markdown fences.
                Original request: {ws_prompt}"""
                retry_code = _llm(_SYS_PROMPT, retry_prompt, max_tokens=6000)
                cleaned_ws = _clean_code(retry_code, "python")
            sf.add("ws_handler.py", cleaned_ws)

        output.services.append(sf)

    output.docker_compose = _docker_compose(services, spec)
    output.env_example = _env_example(services)
    output.readme = _readme(spec)

    return output
