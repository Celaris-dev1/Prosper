"""Settings → Share my builds.   GET /status, POST /consent {agree}, GET /download (the .json file), POST /donate, POST /withdraw."""
import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from core import data_sharing

router = APIRouter()


class Consent(BaseModel):
    agree: bool


def _err(e: Exception):
    code = 403 if isinstance(e, PermissionError) else 404 if isinstance(e, FileNotFoundError) else 413 if isinstance(e, ValueError) else 502
    raise HTTPException(code, str(e))


@router.get("/status")
def status():
    return data_sharing.status()


@router.post("/consent")
def consent(b: Consent):
    return data_sharing.set_consent(b.agree)


@router.get("/download")
def download():
    try:
        payload = data_sharing.export_payload()
    except Exception as e:
        _err(e)
    return Response(json.dumps(payload, ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="prosper-my-builds.json"'})


@router.post("/donate")
async def donate():
    try:
        return await data_sharing.donate()
    except Exception as e:
        _err(e)


@router.post("/withdraw")
async def withdraw():
    try:
        return await data_sharing.withdraw()
    except Exception as e:
        _err(e)
