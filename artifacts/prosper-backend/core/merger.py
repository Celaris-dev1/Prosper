"""
Service Merger
==============
Takes the per-service projects produced by N parallel workers and folds them
into one deliverable bundle:

    services/<service-name>/<all the worker's files>
    docker-compose.yml             ← top-level orchestration
    .env.example                   ← union of every service's env vars
    contracts.md                   ← shared API/data contracts (if any)
    README.md                      ← how to run the whole thing

The merger is **mostly** dumb on purpose: it does NOT rewrite imports or edit
the workers' source. The two things it DOES do beyond stitching:

    1. Detect host-port collisions across services and remap the colliding
       ones to free ports (logged in the README so the user notices).
    2. Generate `depends_on` blocks with `condition: service_healthy` so
       Docker actually waits for upstream services to be ready before
       starting dependents — the original "depends_on: list" form doesn't
       do that.

A `healthcheck` block is auto-emitted for every service so the
`service_healthy` condition above has something to wait on.
"""

from __future__ import annotations

import textwrap
from datetime import datetime, timezone
from typing import Any, Dict, List, Set, Tuple

from core.project_memory import Project, ProjectFile


# Stack → Dockerfile template + base image, used when the service didn't ship
# its own Dockerfile (the architect is asked to include one but sometimes
# forgets).
_DEFAULT_DOCKERFILES = {
    "python+fastapi": textwrap.dedent("""
        FROM python:3.11-slim
        WORKDIR /app
        COPY requirements.txt ./
        RUN pip install --no-cache-dir -r requirements.txt
        COPY . .
        EXPOSE {port}
        CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "{port}"]
    """).strip(),
    "python+cli": textwrap.dedent("""
        FROM python:3.11-slim
        WORKDIR /app
        COPY requirements.txt ./
        RUN pip install --no-cache-dir -r requirements.txt
        COPY . .
        CMD ["python", "main.py"]
    """).strip(),
    "node+express": textwrap.dedent("""
        FROM node:20-alpine
        WORKDIR /app
        COPY package*.json ./
        RUN npm install --omit=dev
        COPY . .
        EXPOSE {port}
        CMD ["node", "index.js"]
    """).strip(),
    "html+js": textwrap.dedent("""
        FROM nginx:alpine
        COPY . /usr/share/nginx/html
        EXPOSE {port}
    """).strip(),
}

# Stack → healthcheck command. For HTTP servers we curl /health; for CLI we
# just check the process exists (compose treats `service_started` as healthy
# in that case via `condition: service_started`).
_DEFAULT_HEALTHCHECKS = {
    "python+fastapi": ("curl", "GET", "/health"),
    "node+express": ("curl", "GET", "/health"),
    "html+js": ("curl", "GET", "/"),
    # python+cli: no http surface
}


def _service_files(prefix: str, files: List[Dict[str, Any]]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for f in files:
        out[f"{prefix}/{f['path']}"] = f["content"]
    return out


def _ensure_dockerfile(svc_files: Dict[str, str], svc_meta: Dict[str, Any], prefix: str) -> None:
    docker_path = f"{prefix}/Dockerfile"
    if docker_path in svc_files:
        return
    stack = svc_meta.get("stack", "")
    port = svc_meta.get("exposes_port", 8000)
    template = _DEFAULT_DOCKERFILES.get(stack)
    if template:
        svc_files[docker_path] = template.format(port=port)


def _resolve_port_collisions(services: List[Dict[str, Any]]) -> Tuple[Dict[str, int], List[str]]:
    """Remap any duplicate host ports. Returns (name -> bound_port, notes)."""
    used: Set[int] = set()
    bound: Dict[str, int] = {}
    notes: List[str] = []
    for svc in services:
        port = svc.get("exposes_port")
        if not port:
            continue
        if port in used:
            new_port = port
            while new_port in used or new_port < 1024:
                new_port += 1
                if new_port > 65535:
                    raise RuntimeError("Ran out of ports while resolving collisions.")
            notes.append(f"Service {svc['name']!r} wanted port {port} but it was taken; remapped host->{new_port} (container still listens on {port}).")
            bound[svc["name"]] = new_port
            used.add(new_port)
        else:
            bound[svc["name"]] = port
            used.add(port)
    return bound, notes


def _compose_yaml(name: str, services: List[Dict[str, Any]], host_ports: Dict[str, int]) -> str:
    lines: List[str] = ["version: \"3.9\"", "", "services:"]
    for svc in services:
        sname = svc["name"]
        container_port = svc.get("exposes_port")
        host_port = host_ports.get(sname, container_port)
        depends = svc.get("depends_on", [])
        env_vars = svc.get("env_vars", [])
        stack = svc.get("stack", "")

        lines.append(f"  {sname}:")
        lines.append(f"    build: ./services/{sname}")
        lines.append(f"    container_name: {name}_{sname}")
        lines.append("    restart: unless-stopped")
        if container_port:
            lines.append("    ports:")
            lines.append(f"      - \"${{HOST_BIND_ADDR:-127.0.0.1}}:{host_port}:{container_port}\"")
        if env_vars:
            lines.append("    environment:")
            for var in env_vars:
                lines.append(f"      {var}: ${{{var}}}")

        # Healthcheck (so depends_on:condition:service_healthy actually waits).
        hc = _DEFAULT_HEALTHCHECKS.get(stack)
        if hc and container_port:
            _tool, _method, path = hc
            lines.append("    healthcheck:")
            # Shell form so we don't depend on curl being in every base image.
            lines.append(
                f"      test: [\"CMD-SHELL\", \"wget -q -O - http://127.0.0.1:{container_port}{path} > /dev/null 2>&1 "
                f"|| curl -fsS http://127.0.0.1:{container_port}{path} > /dev/null 2>&1\"]"
            )
            lines.append("      interval: 10s")
            lines.append("      timeout: 3s")
            lines.append("      retries: 6")
            lines.append("      start_period: 15s")

        if depends:
            lines.append("    depends_on:")
            for d in depends:
                # Find the dep's stack to decide condition.
                dep_meta = next((x for x in services if x.get("name") == d), None)
                dep_stack = (dep_meta or {}).get("stack", "")
                cond = "service_healthy" if dep_stack in _DEFAULT_HEALTHCHECKS else "service_started"
                lines.append(f"      {d}:")
                lines.append(f"        condition: {cond}")
        lines.append("    networks:")
        lines.append("      - prosper_net")
        lines.append("")
    lines.append("networks:")
    lines.append("  prosper_net:")
    lines.append("    driver: bridge")
    return "\n".join(lines) + "\n"


def _env_example(services: List[Dict[str, Any]], shared_env: Dict[str, str]) -> str:
    seen = set()
    out: List[str] = ["# Auto-generated by Foreman", "# Fill these in before `docker-compose up`.", ""]
    if shared_env:
        out.append("# Shared")
        for k, v in shared_env.items():
            if k in seen:
                continue
            out.append(f"{k}={v}")
            seen.add(k)
        out.append("")
    for svc in services:
        env_vars = svc.get("env_vars", [])
        if not env_vars:
            continue
        out.append(f"# {svc['name']}")
        for var in env_vars:
            if var in seen:
                continue
            out.append(f"{var}=")
            seen.add(var)
        out.append("")
    out.append("HOST_BIND_ADDR=127.0.0.1")
    return "\n".join(out) + "\n"


def _contracts_md(plan: Dict[str, Any]) -> str:
    """Pull the architect's contracts (if any) into a single shared doc.

    The mega-architect MAY emit a top-level `contracts` field as either a
    string (free-form description) or a dict { name: spec }. We pass it
    through verbatim so each service team has a stable reference for their
    cross-service interfaces.
    """
    contracts = plan.get("contracts")
    shared_env = plan.get("shared_env", {})
    services = plan.get("services", [])

    parts: List[str] = ["# Cross-Service Contracts", "",
                        "This file is the single source of truth for everything that crosses",
                        "service boundaries: HTTP shapes, env vars, message formats. Workers",
                        "build their service in isolation — when in doubt, this is the contract.",
                        ""]

    if shared_env:
        parts.append("## Shared environment")
        parts.append("")
        for k in shared_env:
            parts.append(f"- `{k}`")
        parts.append("")

    parts.append("## Service endpoints")
    parts.append("")
    parts.append("| Service | Port | Stack | Depends on |")
    parts.append("|---------|------|-------|------------|")
    for s in services:
        deps = ", ".join(s.get("depends_on", []) or []) or "—"
        parts.append(f"| `{s.get('name', '?')}` | {s.get('exposes_port', '-')} | {s.get('stack', '?')} | {deps} |")
    parts.append("")

    if contracts:
        parts.append("## API contracts")
        parts.append("")
        if isinstance(contracts, str):
            parts.append(contracts)
        elif isinstance(contracts, dict):
            for k, v in contracts.items():
                parts.append(f"### {k}")
                parts.append("")
                if isinstance(v, str):
                    parts.append(v)
                else:
                    import json as _json
                    parts.append("```json")
                    parts.append(_json.dumps(v, indent=2))
                    parts.append("```")
                parts.append("")
        else:
            parts.append(str(contracts))
        parts.append("")

    return "\n".join(parts).rstrip() + "\n"


def _readme(name: str, summary: str, services: List[Dict[str, Any]], port_notes: List[str]) -> str:
    rows = "\n".join(
        f"| {s['name']} | {s.get('stack', '?')} | {s.get('exposes_port', '-')} | {s.get('summary', s.get('goal', ''))[:80]} |"
        for s in services
    )
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    notes_block = ""
    if port_notes:
        notes_block = "\n\n## Port remapping notes\n\n" + "\n".join(f"- {n}" for n in port_notes)
    return textwrap.dedent(f"""
        # {name}

        > {summary}

        Built by Prosper Foreman on {when}.

        ## Services

        | Name | Stack | Port | Purpose |
        |------|-------|------|---------|
        {rows}

        See `contracts.md` for cross-service API and env-var contracts.
        {notes_block}

        ## Run

        ```bash
        cp .env.example .env
        # Fill in real values in .env
        docker-compose up --build
        ```

        Compose will wait for each service's `/health` (where applicable)
        before starting its dependents — defined via `depends_on` +
        `condition: service_healthy`.

        ## Layout

        ```
        services/             # one folder per service
        docker-compose.yml    # ties them together
        .env.example          # union of all env vars
        contracts.md          # cross-service contracts
        ```

        Each service is self-contained. To work on one in isolation:

        ```bash
        cd services/<name>
        # follow that service's own README if present
        ```
    """).strip() + "\n"


def merge(
    project_id: str,
    name: str,
    summary: str,
    plan: Dict[str, Any],
    service_files: Dict[str, List[Dict[str, Any]]],
) -> Project:
    """Build a single Project from N worker outputs.

    `plan` is the mega-architect's JSON. `service_files` maps service-name →
    [{path, content, hash}, ...] from that service's worker.
    """
    services_meta = plan.get("services", [])
    shared_env = plan.get("shared_env", {})

    project = Project(
        id=project_id,
        name=name,
        goal=summary,
        description=summary,
    )

    for svc in services_meta:
        sname = svc["name"]
        files = service_files.get(sname, [])
        merged = _service_files(f"services/{sname}", files)
        _ensure_dockerfile(merged, svc, f"services/{sname}")
        for path, content in merged.items():
            project.add_file(ProjectFile(path=path, content=content))

    host_ports, port_notes = _resolve_port_collisions(services_meta)

    project.add_file(ProjectFile(path="docker-compose.yml", content=_compose_yaml(name, services_meta, host_ports)))
    project.add_file(ProjectFile(path=".env.example", content=_env_example(services_meta, shared_env)))
    project.add_file(ProjectFile(path="contracts.md", content=_contracts_md(plan)))
    project.add_file(ProjectFile(path="README.md", content=_readme(name, summary, services_meta, port_notes)))

    project.context["foreman_plan"] = plan
    project.context["port_remap_notes"] = port_notes
    project.context["host_ports"] = host_ports
    return project
