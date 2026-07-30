from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
import uuid

from core.project_memory import Project, ProjectFile

router = APIRouter()

class ProjectCreateRequest(BaseModel):
    name: str
    goal: str
    description: Optional[str] = None

class ProjectFileRequest(BaseModel):
    path: str
    content: str
    hash: str

class ProjectUpdateRequest(BaseModel):
    project_id: str
    name: Optional[str] = None
    goal: Optional[str] = None
    description: Optional[str] = None
    files: Optional[List[ProjectFileRequest]] = None

@router.post("/create", summary="Create a new project")
async def create_project(req: ProjectCreateRequest, request: Request):
    project_id = str(uuid.uuid4())
    project = Project(id=project_id, name=req.name, goal=req.goal, description=req.description)
    request.app.state.projects.save_project(project)
    return {"status": "Project created", "project_id": project_id, "name": req.name}

@router.get("/list", summary="List all projects")
async def list_projects(request: Request):
    projects = request.app.state.projects.list_projects()
    return {"status": "ok", "projects": projects}

@router.get("/{project_id}", summary="Get project details")
async def get_project(project_id: str, request: Request):
    project = request.app.state.projects.load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "ok", "project": project.to_dict()}

@router.post("/update", summary="Update an existing project")
async def update_project(req: ProjectUpdateRequest, request: Request):
    project = request.app.state.projects.load_project(req.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if req.name: project.name = req.name
    if req.goal: project.goal = req.goal
    if req.description: project.description = req.description
    
    if req.files:
        for file_data in req.files:
            project_file = ProjectFile(path=file_data.path, content=file_data.content, hash=file_data.hash)
            project.add_file(project_file)

    request.app.state.projects.save_project(project)
    return {"status": "Project updated", "project_id": req.project_id}

@router.post("/{project_id}/add_file", summary="Add a file to a project")
async def add_file_to_project(project_id: str, req: ProjectFileRequest, request: Request):
    project = request.app.state.projects.load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project_file = ProjectFile(path=req.path, content=req.content, hash=req.hash)
    project.add_file(project_file)
    request.app.state.projects.save_project(project)
    return {"status": "File added to project", "project_id": project_id, "path": req.path}

@router.get("/{project_id}/get_file", summary="Get a file from a project")
async def get_file_from_project(project_id: str, path: str, request: Request):
    project = request.app.state.projects.load_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project_file = project.get_file(path)
    if not project_file:
        raise HTTPException(status_code=404, detail="File not found in project")
    
    return {"status": "ok", "file": project_file.to_dict()}
