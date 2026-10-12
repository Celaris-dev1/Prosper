"""/user-packs: add your own template, add-on, asset set or skill as a zip.

    GET    /user-packs               what you have added
    POST   /user-packs               upload one zip (multipart: file, name, kind, engine, summary, tags, license)
    DELETE /user-packs/{id}          remove one

Prosper uses everything you add as reference material when it builds a game, and lists it next to the built-in packs.
The zip is checked before anything is stored (see conductor/packs/user_packs.py).
"""
from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from conductor.packs import user_packs

router = APIRouter()


@router.get("", summary="List the packs you added")
def list_packs():
    return {"packs": user_packs.listing(), "kinds": list(user_packs.USER_KINDS),
            "limits": {"max_zip_mb": user_packs.MAX_ARCHIVE_BYTES // (1024 * 1024), "max_files": user_packs.MAX_FILES,
                       "allowed_types": sorted(user_packs.ALLOWED_SUFFIXES)}}


@router.post("", summary="Add a pack from a zip", status_code=201)
async def add_pack(file: UploadFile = File(...), name: str = Form(""), kind: str = Form(""), engine: str = Form(""),
                   summary: str = Form(""), tags: str = Form(""), license: str = Form(""), replace: str = Form("")):
    data = await file.read(user_packs.MAX_ARCHIVE_BYTES + 1)
    res = user_packs.import_archive(data, name=name, kind=kind, engine=engine, summary=summary, license_spdx=license, replace=replace,
                                    tags=[t for t in tags.split(",") if t.strip()])
    if not res["ok"]:
        raise HTTPException(status_code=422, detail=res["reason"])
    return res


@router.delete("/{pack_id}", summary="Remove a pack you added")
def delete_pack(pack_id: str):
    if not user_packs.remove(pack_id):
        raise HTTPException(status_code=404, detail="no such user pack")
    return {"ok": True, "id": pack_id}
