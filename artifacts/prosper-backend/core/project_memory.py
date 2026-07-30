import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class ProjectFile:
    def __init__(self, path: str, content: str, hash: Optional[str] = None, last_modified: Optional[datetime] = None):
        self.path = path
        self.content = content
        # Always compute server-side if not provided so callers can't pass garbage.
        self.hash = hash or _content_hash(content)
        self.last_modified = last_modified or _utcnow()

    def to_dict(self):
        return {
            "path": self.path,
            "content": self.content,
            "hash": self.hash,
            "last_modified": self.last_modified.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict):
        return cls(
            path=data["path"],
            content=data["content"],
            hash=data.get("hash") or _content_hash(data["content"]),
            last_modified=datetime.fromisoformat(data["last_modified"]),
        )


class Project:
    def __init__(
        self,
        id: str,
        name: str,
        goal: str,
        description: str,
        files: Optional[Dict[str, ProjectFile]] = None,
        context: Optional[Dict] = None,
        created_at: Optional[datetime] = None,
        last_updated: Optional[datetime] = None,
    ):
        self.id = id
        self.name = name
        self.goal = goal
        self.description = description
        self.files = files or {}
        self.context: Dict = context or {}
        self.created_at = created_at or _utcnow()
        self.last_updated = last_updated or _utcnow()

    def add_file(self, file: ProjectFile):
        self.files[file.path] = file
        self.last_updated = _utcnow()

    def get_file(self, path: str) -> Optional[ProjectFile]:
        return self.files.get(path)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "goal": self.goal,
            "description": self.description,
            "files": {path: file.to_dict() for path, file in self.files.items()},
            "context": self.context,
            "created_at": self.created_at.isoformat(),
            "last_updated": self.last_updated.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict):
        files = {path: ProjectFile.from_dict(file_data) for path, file_data in data.get("files", {}).items()}
        return cls(
            id=data["id"],
            name=data["name"],
            goal=data["goal"],
            description=data["description"],
            files=files,
            context=data.get("context", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            last_updated=datetime.fromisoformat(data["last_updated"]),
        )


class ProjectMemory:
    def __init__(self, base_path: Optional[str] = None):
        self.base_path = base_path or os.getenv(
            "PROSPER_PROJECTS_DIR",
            os.path.join(os.getenv("PROSPER_WORKSPACE_DIR", "/workspace"), "projects"),
        )
        os.makedirs(self.base_path, exist_ok=True)

    def _project_path(self, project_id: str) -> str:
        # Defensive: prevent path traversal via project_id.
        safe = os.path.basename(project_id)
        return os.path.join(self.base_path, f"{safe}.json")

    def save_project(self, project: Project) -> None:
        path = self._project_path(project.id)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(project.to_dict(), f, indent=2)
        os.replace(tmp, path)

    def load_project(self, project_id: str) -> Optional[Project]:
        path = self._project_path(project_id)
        if not os.path.exists(path):
            return None
        with open(path, "r") as f:
            return Project.from_dict(json.load(f))

    def list_projects(self) -> List[Dict]:
        projects = []
        for filename in os.listdir(self.base_path):
            if filename.endswith(".json"):
                project_id = filename[:-len(".json")]
                project = self.load_project(project_id)
                if project:
                    projects.append({
                        "id": project.id,
                        "name": project.name,
                        "goal": project.goal,
                        "last_updated": project.last_updated.isoformat(),
                    })
        return projects
