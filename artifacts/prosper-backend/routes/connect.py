"""
Commandment 5 - /connect (CONNECT)
Integration Hub: Gmail, Calendar, Drive, GitHub, Vercel, Zapier.
Google libs are imported lazily so missing OAuth deps don't crash startup.
"""
import asyncio
import base64
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

WORKSPACE_DIR = os.getenv("PROSPER_WORKSPACE_DIR", "/workspace")


async def _http_request_with_retry(
    method: str,
    url: str,
    headers: Optional[dict] = None,
    json: Optional[dict] = None,
    max_retries: int = 3,
    timeout: int = 30,
    accept_404: bool = False,
) -> httpx.Response:
    """HTTP with exponential backoff. Set accept_404=True to NOT raise on 404."""
    last_error: Optional[Exception] = None
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                m = method.upper()
                if m == "GET":
                    resp = await client.get(url, headers=headers)
                elif m == "POST":
                    resp = await client.post(url, headers=headers, json=json)
                elif m == "PUT":
                    resp = await client.put(url, headers=headers, json=json)
                elif m == "DELETE":
                    resp = await client.delete(url, headers=headers)
                else:
                    raise ValueError(f"Unsupported method: {method}")

                if resp.status_code >= 500 and attempt < max_retries - 1:
                    await asyncio.sleep(1 * (2 ** attempt))
                    continue
                if accept_404 and resp.status_code == 404:
                    return resp
                resp.raise_for_status()
                return resp
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                await asyncio.sleep(1 * (2 ** attempt))
    assert last_error is not None
    raise last_error


def _google_creds():
    """Lazy import google libs so a missing dep doesn't crash the orchestrator."""
    try:
        from google.oauth2.credentials import Credentials
    except ImportError as e:
        raise HTTPException(503, f"google-auth not installed: {e}")
    # Least-privilege scopes:
    #  - Gmail: read + send only (no delete/modify)
    #  - Drive: only files this app created or opened (drive.file)
    #  - Calendar: events only (no calendar settings/ACL)
    return Credentials(
        token=os.getenv("GOOGLE_ACCESS_TOKEN"),
        refresh_token=os.getenv("GOOGLE_REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        scopes=[
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.send",
            "https://www.googleapis.com/auth/calendar.events",
            "https://www.googleapis.com/auth/drive.file",
        ],
    )


def _google_service(api: str, version: str):
    try:
        from googleapiclient.discovery import build
    except ImportError as e:
        raise HTTPException(503, f"google-api-python-client not installed: {e}")
    return build(api, version, credentials=_google_creds())


# ── GMAIL ─────────────────────────────────────────────────────
class GmailRequest(BaseModel):
    action: str
    query: Optional[str] = "is:unread"
    max_results: Optional[int] = 10
    to: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    message_id: Optional[str] = None
    label: Optional[str] = None


@router.post("/gmail", summary="Gmail: read, send, search, label")
async def gmail(req: GmailRequest):
    service = _google_service("gmail", "v1")

    if req.action == "read":
        results = service.users().messages().list(
            userId="me", q=req.query, maxResults=req.max_results,
        ).execute()
        messages = results.get("messages", [])
        emails = []
        for msg in messages[: req.max_results]:
            m = service.users().messages().get(userId="me", id=msg["id"], format="metadata").execute()
            headers = {h["name"]: h["value"] for h in m["payload"]["headers"]}
            emails.append({
                "id": m["id"],
                "from": headers.get("From", ""),
                "subject": headers.get("Subject", ""),
                "date": headers.get("Date", ""),
                "snippet": m.get("snippet", ""),
            })
        return {"action": "read", "count": len(emails), "emails": emails}

    if req.action == "send":
        if not all([req.to, req.subject, req.body]):
            raise HTTPException(400, "send requires: to, subject, body")
        msg = MIMEMultipart()
        msg["To"] = req.to
        msg["Subject"] = req.subject
        msg.attach(MIMEText(req.body, "plain"))
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        result = service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return {"action": "sent", "message_id": result["id"], "to": req.to}

    if req.action == "search":
        results = service.users().messages().list(
            userId="me", q=req.query, maxResults=req.max_results,
        ).execute()
        return {"action": "search", "query": req.query, "results": results.get("messages", [])}

    raise HTTPException(400, f"Unknown gmail action: {req.action}")


# ── GOOGLE CALENDAR ──────────────────────────────────────────
class CalendarRequest(BaseModel):
    action: str
    max_results: Optional[int] = 10
    time_min: Optional[str] = None
    time_max: Optional[str] = None
    summary: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    description: Optional[str] = None
    event_id: Optional[str] = None


@router.post("/calendar", summary="Google Calendar")
async def calendar(req: CalendarRequest):
    service = _google_service("calendar", "v3")

    if req.action == "list":
        kwargs = {
            "calendarId": "primary",
            "maxResults": req.max_results,
            "singleEvents": True,
            "orderBy": "startTime",
        }
        if req.time_min:
            kwargs["timeMin"] = req.time_min
        if req.time_max:
            kwargs["timeMax"] = req.time_max
        events = service.events().list(**kwargs).execute()
        return {"action": "list", "events": events.get("items", [])}

    if req.action == "create":
        if not all([req.summary, req.start, req.end]):
            raise HTTPException(400, "create requires: summary, start, end")
        event = {
            "summary": req.summary,
            "description": req.description or "",
            "start": {"dateTime": req.start, "timeZone": "UTC"},
            "end": {"dateTime": req.end, "timeZone": "UTC"},
        }
        result = service.events().insert(calendarId="primary", body=event).execute()
        return {"action": "created", "event_id": result["id"], "link": result.get("htmlLink")}

    if req.action == "delete":
        if not req.event_id:
            raise HTTPException(400, "delete requires: event_id")
        service.events().delete(calendarId="primary", eventId=req.event_id).execute()
        return {"action": "deleted", "event_id": req.event_id}

    raise HTTPException(400, f"Unknown calendar action: {req.action}")


# ── GOOGLE DRIVE ─────────────────────────────────────────────
class DriveRequest(BaseModel):
    action: str
    query: Optional[str] = None
    max_results: Optional[int] = 10
    file_id: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = "reader"


@router.post("/drive", summary="Google Drive")
async def drive(req: DriveRequest):
    service = _google_service("drive", "v3")

    if req.action == "list":
        result = service.files().list(
            q=req.query or "",
            pageSize=req.max_results,
            fields="files(id,name,mimeType,size,modifiedTime)",
        ).execute()
        return {"action": "list", "files": result.get("files", [])}

    if req.action == "share":
        if not all([req.file_id, req.email]):
            raise HTTPException(400, "share requires: file_id, email")
        permission = {"type": "user", "role": req.role, "emailAddress": req.email}
        service.permissions().create(fileId=req.file_id, body=permission).execute()
        return {"action": "shared", "file_id": req.file_id, "shared_with": req.email, "role": req.role}

    if req.action == "info":
        if not req.file_id:
            raise HTTPException(400, "info requires: file_id")
        f = service.files().get(
            fileId=req.file_id,
            fields="id,name,mimeType,size,modifiedTime,webViewLink",
        ).execute()
        return {"action": "info", "file": f}

    if req.action == "download":
        if not req.file_id:
            raise HTTPException(400, "download requires: file_id")
        try:
            from googleapiclient.http import MediaIoBaseDownload
        except ImportError as e:
            raise HTTPException(503, f"google-api-python-client missing: {e}")
        import io

        api_request = service.files().get_media(fileId=req.file_id)
        file_metadata = service.files().get(fileId=req.file_id).execute()
        filename = os.path.basename(file_metadata.get("name", "downloaded_file"))
        os.makedirs(WORKSPACE_DIR, exist_ok=True)
        save_path = os.path.join(WORKSPACE_DIR, filename)

        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, api_request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        with open(save_path, "wb") as f:
            f.write(fh.getvalue())

        return {
            "action": "download",
            "status": "success",
            "message": f"Downloaded {filename} to {WORKSPACE_DIR}",
            "path": save_path,
        }

    raise HTTPException(400, f"Unknown drive action: {req.action}")


# ── GITHUB ───────────────────────────────────────────────────
# Re-read env per request so token rotation doesn't require a restart.
def _github_token() -> str:
    return os.getenv("GITHUB_PAT", "")

GITHUB_BASE = "https://api.github.com"


class GitHubRequest(BaseModel):
    action: str
    repo: Optional[str] = None
    filename: Optional[str] = None
    content: Optional[str] = None
    message: Optional[str] = "Prosper commit"
    branch: Optional[str] = "main"
    title: Optional[str] = None
    body: Optional[str] = None
    private: Optional[bool] = True
    name: Optional[str] = None


@router.post("/github", summary="GitHub via REST API")
async def github(req: GitHubRequest):
    token = _github_token()
    if not token:
        raise HTTPException(503, "GITHUB_PAT not configured in .env")
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    if req.action == "list_repos":
        resp = await _http_request_with_retry(
            "GET", f"{GITHUB_BASE}/user/repos?per_page=30&sort=updated", headers=headers,
        )
        repos = [
            {"name": r["name"], "private": r["private"], "url": r["html_url"], "updated": r["updated_at"]}
            for r in resp.json()
        ]
        return {"action": "list_repos", "count": len(repos), "repos": repos}

    if req.action == "create_repo":
        if not req.name:
            raise HTTPException(400, "create_repo requires: name")
        resp = await _http_request_with_retry(
            "POST", f"{GITHUB_BASE}/user/repos", headers=headers,
            json={"name": req.name, "private": req.private, "auto_init": True},
        )
        data = resp.json()
        return {"action": "created", "repo": data["full_name"], "url": data["html_url"]}

    if req.action == "push_file":
        if not all([req.repo, req.filename, req.content]):
            raise HTTPException(400, "push_file requires: repo, filename, content")
        encoded = base64.b64encode(req.content.encode()).decode()
        # Use accept_404=True so the existence check doesn't raise on missing files.
        check = await _http_request_with_retry(
            "GET", f"{GITHUB_BASE}/repos/{req.repo}/contents/{req.filename}",
            headers=headers, accept_404=True,
        )
        body = {"message": req.message, "content": encoded, "branch": req.branch}
        if check.status_code == 200:
            body["sha"] = check.json()["sha"]
        await _http_request_with_retry(
            "PUT", f"{GITHUB_BASE}/repos/{req.repo}/contents/{req.filename}",
            headers=headers, json=body,
        )
        return {"action": "pushed", "file": req.filename, "repo": req.repo, "branch": req.branch}

    if req.action == "list_issues":
        if not req.repo:
            raise HTTPException(400, "list_issues requires: repo")
        resp = await _http_request_with_retry(
            "GET", f"{GITHUB_BASE}/repos/{req.repo}/issues?state=open&per_page=20",
            headers=headers,
        )
        return {"action": "list_issues", "issues": resp.json()}

    if req.action == "create_issue":
        if not all([req.repo, req.title]):
            raise HTTPException(400, "create_issue requires: repo, title")
        resp = await _http_request_with_retry(
            "POST", f"{GITHUB_BASE}/repos/{req.repo}/issues",
            headers=headers, json={"title": req.title, "body": req.body or ""},
        )
        data = resp.json()
        return {"action": "issue_created", "number": data["number"], "url": data["html_url"]}

    raise HTTPException(400, f"Unknown github action: {req.action}")


# ── VERCEL ───────────────────────────────────────────────────
def _vercel_token() -> str:
    return os.getenv("VERCEL_TOKEN", "")

VERCEL_BASE = "https://api.vercel.com"


class VercelRequest(BaseModel):
    action: str
    project_id: Optional[str] = None
    project_name: Optional[str] = None
    deployment_id: Optional[str] = None
    github_repo: Optional[str] = None
    branch: Optional[str] = "main"
    env_vars: Optional[dict] = {}


@router.post("/vercel", summary="Vercel via REST API")
async def vercel(req: VercelRequest):
    token = _vercel_token()
    if not token:
        raise HTTPException(503, "VERCEL_TOKEN not configured in .env")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    if req.action == "list_projects":
        resp = await _http_request_with_retry("GET", f"{VERCEL_BASE}/v9/projects?limit=20", headers=headers)
        projects = [
            {"id": p["id"], "name": p["name"], "framework": p.get("framework"), "updated": p.get("updatedAt")}
            for p in resp.json().get("projects", [])
        ]
        return {"action": "list_projects", "count": len(projects), "projects": projects}

    if req.action == "list_deployments":
        url = f"{VERCEL_BASE}/v6/deployments?limit=10"
        if req.project_id:
            url += f"&projectId={req.project_id}"
        resp = await _http_request_with_retry("GET", url, headers=headers)
        return {
            "action": "list_deployments",
            "count": len(resp.json().get("deployments", [])),
            "deployments": resp.json().get("deployments", []),
        }

    if req.action == "get_deployment":
        if not req.deployment_id:
            raise HTTPException(400, "get_deployment requires: deployment_id")
        resp = await _http_request_with_retry(
            "GET", f"{VERCEL_BASE}/v13/deployments/{req.deployment_id}", headers=headers,
        )
        return {"action": "get_deployment", "deployment": resp.json()}

    if req.action == "deploy":
        if not req.github_repo:
            raise HTTPException(400, "deploy requires: github_repo (owner/repo)")
        owner, repo = req.github_repo.split("/", 1)
        payload = {
            "name": req.project_name or repo,
            "gitSource": {"type": "github", "repo": repo, "ref": req.branch, "org": owner},
        }
        if req.env_vars:
            payload["env"] = [{"key": k, "value": v, "type": "plain"} for k, v in req.env_vars.items()]
        resp = await _http_request_with_retry(
            "POST", f"{VERCEL_BASE}/v13/deployments", headers=headers, json=payload,
        )
        data = resp.json()
        return {
            "action": "deployed",
            "deployment_id": data.get("id"),
            "url": f"https://{data.get('url')}",
            "status": data.get("readyState"),
        }

    raise HTTPException(400, f"Unknown vercel action: {req.action}")


# ── ZAPIER ───────────────────────────────────────────────────
def _zapier_default_url() -> str:
    return os.getenv("ZAPIER_WEBHOOK_URL", "")


def _zapier_allowed_hosts() -> set[str]:
    """Hosts permitted for the optional `webhook_url` override.
    Defaults to Zapier's own webhook host. Set PROSPER_ZAPIER_ALLOWED_HOSTS
    (comma-separated) to override.
    """
    raw = os.getenv("PROSPER_ZAPIER_ALLOWED_HOSTS", "hooks.zapier.com")
    return {h.strip().lower() for h in raw.split(",") if h.strip()}


class ZapierRequest(BaseModel):
    action: str
    payload: dict
    webhook_url: Optional[str] = None


@router.post("/zapier", summary="Zapier webhooks")
async def zapier(req: ZapierRequest):
    url = req.webhook_url or _zapier_default_url()
    if not url:
        raise HTTPException(400, "Zapier Webhook URL not configured. Provide in request or .env.")

    # SSRF guard: only allow webhooks to an explicit host allowlist when the
    # caller overrides the env-configured URL. Otherwise the orchestrator can
    # be tricked into POSTing arbitrary JSON to any URL on the internet.
    if req.webhook_url:
        from urllib.parse import urlparse
        parsed = urlparse(req.webhook_url)
        if parsed.scheme not in ("https",):
            raise HTTPException(400, "webhook_url must use https")
        host = (parsed.hostname or "").lower()
        if host not in _zapier_allowed_hosts():
            raise HTTPException(
                400,
                f"webhook_url host '{host}' not in allowlist. "
                f"Set PROSPER_ZAPIER_ALLOWED_HOSTS to permit it.",
            )

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.post(url, json=req.payload)
            resp.raise_for_status()
            return {
                "status": "triggered",
                "zapier_response": resp.json() if resp.content else "OK",
                "payload_sent": req.payload,
            }
        except Exception as e:
            raise HTTPException(502, f"Zapier Webhook failed: {e}")


# ── CONNECTION STATUS ────────────────────────────────────────
@router.get("/status", summary="Check all integration statuses")
async def connection_status():
    def _prefix(v: str) -> str:
        return (v[:8] + "...") if v else "not set"

    google_configured = all([
        os.getenv("GOOGLE_CLIENT_ID"),
        os.getenv("GOOGLE_CLIENT_SECRET"),
        os.getenv("GOOGLE_REFRESH_TOKEN"),
    ])

    gh_tok = _github_token()
    vc_tok = _vercel_token()
    results = {
        "google_ai":  {"configured": bool(os.getenv("GOOGLE_API_KEY")),     "key_prefix": _prefix(os.getenv("GOOGLE_API_KEY", ""))},
        "groq":       {"configured": bool(os.getenv("GROQ_API_KEY")),       "key_prefix": _prefix(os.getenv("GROQ_API_KEY", ""))},
        "nvidia":     {"configured": bool(os.getenv("NVIDIA_API_KEY")),     "key_prefix": _prefix(os.getenv("NVIDIA_API_KEY", ""))},
        "openrouter": {"configured": bool(os.getenv("OPENROUTER_API_KEY")), "key_prefix": _prefix(os.getenv("OPENROUTER_API_KEY", ""))},
        "upstash":    {"configured": bool(os.getenv("UPSTASH_REDIS_REST_URL") and os.getenv("UPSTASH_REDIS_REST_TOKEN"))},
        "telegram":   {"configured": bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHANNEL_ID"))},
        "google":     {"configured": google_configured, "services": ["gmail", "calendar", "drive"]},
        "github":     {"configured": bool(gh_tok), "key_prefix": _prefix(gh_tok)},
        "vercel":     {"configured": bool(vc_tok), "key_prefix": _prefix(vc_tok)},
        "zapier":     {"configured": bool(_zapier_default_url())},
    }
    all_ok = all(v["configured"] for v in results.values())
    return {"all_configured": all_ok, "integrations": results}
