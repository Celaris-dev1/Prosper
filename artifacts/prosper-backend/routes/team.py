"""
Commandment 14 - /team (TEAM NETWORK)
Multi-Instance Collaboration & Shared Knowledge.
"""
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional

router = APIRouter()


def _validate_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("url must be a valid http(s) URL with a host")
    return url


class RegisterRequest(BaseModel):
    instance_id: str = Field(min_length=3, max_length=128)
    name: str = Field(min_length=1, max_length=128)
    url: str
    capabilities: List[str] = Field(default_factory=list)

    @field_validator("url")
    @classmethod
    def _check_url(cls, v: str) -> str:
        return _validate_url(v)


class KnowledgeShareRequest(BaseModel):
    title: str = Field(min_length=1, max_length=512)
    content: str = Field(min_length=1)
    tags: Optional[List[str]] = []


class TeamSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    tags: Optional[List[str]] = None


class TaskDelegateRequest(BaseModel):
    task: str = Field(min_length=1)
    target_instance_id: Optional[str] = None


class CoordinateResearchRequest(BaseModel):
    topic: str = Field(min_length=1)


class ReceiveKnowledgeRequest(BaseModel):
    id: str = Field(min_length=3, max_length=128)
    instance_id: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[List[str]] = []
    created_at: Optional[str] = None


@router.post("/register", summary="Register an instance with this team")
async def register_instance(req: RegisterRequest, request: Request):
    """Register another PROSPER instance. The auth middleware already verified
    the caller knows the shared secret."""
    team = request.app.state.team_network
    from core.team_network import TeamInstance, InstanceStatus

    # Reject obvious self-registration / duplicates with a different URL.
    if req.instance_id == team.instance_id:
        raise HTTPException(400, "Cannot register self")

    instance = TeamInstance(
        id=req.instance_id,
        name=req.name,
        url=req.url,
        # The peer authenticated using OUR secret, so reuse it for replies.
        secret=team.instance_secret,
        status=InstanceStatus.ONLINE,
        capabilities=req.capabilities,
    )
    team._known_instances[req.instance_id] = instance
    return {"status": "registered", "instance_id": req.instance_id}


@router.post("/receive_knowledge", summary="Receive shared knowledge from another instance")
async def receive_knowledge(req: ReceiveKnowledgeRequest, request: Request):
    team = request.app.state.team_network
    await team.working.set(f"team:knowledge:{req.id}", req.model_dump())
    return {"status": "received"}


@router.post("/search", summary="Search team knowledge base")
async def search_team(req: TeamSearchRequest, request: Request):
    team = request.app.state.team_network
    results = await team.search_team_knowledge(req.query, req.tags)
    return {"results": results}


@router.get("/status", summary="Get team status")
async def get_team_status(request: Request):
    team = request.app.state.team_network
    return await team.get_team_status()


@router.post("/share", summary="Share knowledge with team")
async def share_knowledge(req: KnowledgeShareRequest, request: Request):
    team = request.app.state.team_network
    knowledge_id = await team.share_knowledge(
        title=req.title,
        content=req.content,
        tags=req.tags,
    )
    return {"status": "shared", "knowledge_id": knowledge_id}


@router.post("/delegate", summary="Delegate task to another instance")
async def delegate_task(req: TaskDelegateRequest, request: Request):
    team = request.app.state.team_network
    return await team.delegate_task(req.task, req.target_instance_id)


@router.post("/coordinate_research", summary="Coordinate research across team")
async def coordinate_research(req: CoordinateResearchRequest, request: Request):
    team = request.app.state.team_network
    return await team.coordinate_research(req.topic)


@router.get("/instances", summary="List all known instances")
async def list_instances(request: Request):
    team = request.app.state.team_network
    instances = await team.discover_instances()
    return {
        "count": len(instances),
        "instances": [
            {
                "id": i.id,
                "name": i.name,
                "url": i.url,
                "status": i.status.value,
                "capabilities": i.capabilities,
            }
            for i in instances
        ],
    }
