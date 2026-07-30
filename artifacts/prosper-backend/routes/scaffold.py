"""
Commandment 12 - /scaffold (SCAFFOLD)
Autonomous SaaS scaffolding: parses LLM output into individual files.
"""
import os
import re
import uuid
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from core.llm import llm_call
from core.project_memory import Project, ProjectFile

router = APIRouter()


class ScaffoldRequest(BaseModel):
    project_name: str
    description: str
    features: List[str]
    tech_stack: Optional[str] = "react-fastapi"
    auto_deploy: Optional[bool] = False


class EnvSetupRequest(BaseModel):
    project_id: str
    services: Dict[str, Dict[str, str]]


SCAFFOLD_SYSTEM = """You are Prosper's Scaffolding Engine.
Generate a complete project structure as a series of files.

For EACH file, output:
=== FILE: <relative/path/to/file.ext> ===
```<lang>
<file contents>
```

Use that exact delimiter so the orchestrator can parse files reliably.
No explanatory prose between files."""


_FILE_BLOCK = re.compile(
    r"===\s*FILE:\s*(?P<path>[^\n=]+?)\s*===\s*\n"
    r"(?:```[^\n]*\n)?"
    r"(?P<body>.*?)"
    r"(?:\n```)?"
    r"(?=(?:\n===\s*FILE:)|\Z)",
    re.DOTALL,
)


def _safe_relpath(raw: str, root: str = "/scaffold_root") -> Optional[str]:
    """Return raw if it resolves cleanly *under* root, else None.

    Defends against:
      - absolute paths (`/etc/passwd`)
      - parent traversal (`../`, `....//`)
      - Windows-style absolute paths (`C:\\...`)
      - UNC paths (`\\\\?\\...`)
      - empty / control-char paths
    """
    if not raw or any(c in raw for c in ("\x00", "\r", "\n")):
        return None
    cleaned = raw.strip().lstrip("/").lstrip("\\")
    # Reject Windows drive letters and UNC.
    if re.match(r"^[a-zA-Z]:[\\/]", cleaned) or cleaned.startswith("\\\\"):
        return None
    # Normalise + verify the joined path is still inside `root`.
    joined = os.path.normpath(os.path.join(root, cleaned))
    if not joined.startswith(root.rstrip("/") + os.sep):
        return None
    rel = os.path.relpath(joined, root)
    if rel.startswith("..") or rel == ".":
        return None
    return rel


def _parse_scaffold(text: str) -> Dict[str, str]:
    """Parse LLM output into {path: content}. Returns {} when nothing matches."""
    out: Dict[str, str] = {}
    for m in _FILE_BLOCK.finditer(text):
        raw_path = m.group("path").strip()
        body = m.group("body").strip("\n")
        # strip a final fence if present
        if body.endswith("```"):
            body = body[: -3].rstrip("\n")
        safe = _safe_relpath(raw_path)
        if safe:
            out[safe] = body
    return out


@router.post("/create", summary="Create a new project with full scaffolding")
async def create_scaffold(req: ScaffoldRequest, request: Request):
    project_id = str(uuid.uuid4())
    project = Project(
        id=project_id,
        name=req.project_name,
        goal=f"Build {req.project_name} with features: {', '.join(req.features)}",
        description=req.description,
    )

    features_str = "\n".join(f"- {f}" for f in req.features)
    prompt = f"""Create a complete project structure for: {req.project_name}

Description: {req.description}

Features to include:
{features_str}

Tech Stack: {req.tech_stack}

Generate the following files (use the === FILE: <path> === delimiter for each):
1. package.json or requirements.txt
2. Frontend component structure
3. Backend API routes
4. Database schema
5. Environment template (.env.example)
6. Docker configuration
7. Deployment setup

For each file, provide complete, production-ready code."""

    scaffold_text = await llm_call(prompt, system=SCAFFOLD_SYSTEM, mode="plan")

    parsed = _parse_scaffold(scaffold_text)
    if parsed:
        for path, content in parsed.items():
            project.add_file(ProjectFile(path=path, content=content))
    else:
        # Fallback: keep the raw output as a single doc.
        project.add_file(ProjectFile(path="SCAFFOLD.md", content=scaffold_text))

    env_template = """# Environment Variables Template
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
CLERK_API_KEY=your_clerk_api_key
CLERK_SECRET_KEY=your_clerk_secret_key
STRIPE_API_KEY=your_stripe_api_key
STRIPE_SECRET_KEY=your_stripe_secret_key
SENDGRID_API_KEY=your_sendgrid_api_key
VITE_API_URL=http://localhost:8000
VITE_PUBLIC_KEY=your_public_key
SECRET_KEY=your_secret_key
DEBUG=false
"""
    project.add_file(ProjectFile(path=".env.example", content=env_template))

    request.app.state.projects.save_project(project)

    return {
        "status": "Scaffold created",
        "project_id": project_id,
        "project_name": req.project_name,
        "features": req.features,
        "files_created": list(project.files.keys()),
        "next_step": f"Call /scaffold/setup_env with project_id={project_id} to configure services",
    }


@router.post("/setup_env", summary="Auto-setup environment variables and services")
async def setup_environment(req: EnvSetupRequest, request: Request):
    project = request.app.state.projects.load_project(req.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    env_content = "# Auto-generated environment configuration\n\n"
    for service, config in req.services.items():
        env_content += f"# {service.upper()}\n"
        for key, value in config.items():
            env_content += f"{service.upper()}_{key.upper()}={value}\n"
        env_content += "\n"

    project.add_file(ProjectFile(path=".env", content=env_content))

    config_prompt = f"""
The user has provided credentials for: {', '.join(req.services.keys())}.

Project Goal: {project.goal}

For each service, generate the API calls or configuration steps to:
1. Setup Stripe products/webhooks (if stripe in services)
2. Configure Clerk auth (if clerk in services)
3. Initialise database schema (if database in services)
4. Verify SendGrid sender (if sendgrid in services)

Output a plan for Prosper to execute these steps autonomously."""

    config_plan = await llm_call(
        config_prompt,
        system="You are Prosper's Service Integrator. Create an autonomous execution plan for service setup.",
        mode="plan",
    )

    project.context["service_setup_plan"] = config_plan
    request.app.state.projects.save_project(project)

    return {
        "status": "Environment configured and setup plan generated",
        "project_id": req.project_id,
        "services_configured": list(req.services.keys()),
        "setup_plan": config_plan,
        "next_step": "Execute the generated setup_plan using /autonomous/task",
    }


@router.post("/generate_files", summary="Generate specific project files")
async def generate_files(project_id: str, file_specs: List[Dict], request: Request):
    project = request.app.state.projects.load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    for spec in file_specs:
        prompt = f"""Generate the file: {spec['path']}

Description: {spec['description']}

Context from project:
{project.goal}

Generate complete, production-ready code."""
        generated = await llm_call(prompt, system=SCAFFOLD_SYSTEM, mode="code")
        project.add_file(ProjectFile(path=spec["path"], content=generated))

    request.app.state.projects.save_project(project)
    return {
        "status": "Files generated",
        "project_id": project_id,
        "files_created": [spec["path"] for spec in file_specs],
    }
