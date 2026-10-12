"""/user-packs: add your own template, add-on, asset set or skill as a zip.

    GET    /user-packs               what you have added
    POST   /user-packs               upload one zip (multipart: file, name, kind, engine, summary, tags, license)
    DELETE /user-packs/{id}          remove one

Prosper uses everything you add as reference material when it builds a game, and lists it next to the built-in packs.
The zip is checked before anything is stored (see conductor/packs/user_packs.py).
"""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Body, File, Form, HTTPException, UploadFile

from conductor.packs import user_packs

router = APIRouter()


@router.get("", summary="List the packs you added")
def list_packs():
    st = user_packs.get_settings()
    packs = [{**p, "enabled": p["id"] not in st["disabled"], "start": p["kind"] == "template" and p["id"] not in st["start_off"]}
             for p in user_packs.listing()]
    for p in packs:
        p.pop("knobs", None)
    return {"packs": packs, "settings": {"use_in_builds": st["use_in_builds"], "start_from_templates": st["start_from_templates"]},
            "kinds": list(user_packs.USER_KINDS),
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


@router.get("/settings", summary="How Prosper uses your packs")
def read_settings():
    st = user_packs.get_settings()
    return {"use_in_builds": st["use_in_builds"], "start_from_templates": st["start_from_templates"]}


@router.put("/settings", summary="Turn your packs on or off for builds")
def write_settings(body: dict = Body(...)):
    st = user_packs.set_settings(use_in_builds=body.get("use_in_builds"), start_from_templates=body.get("start_from_templates"))
    return {"use_in_builds": st["use_in_builds"], "start_from_templates": st["start_from_templates"]}


@router.patch("/{pack_id}", summary="Turn one pack on or off")
def patch_pack(pack_id: str, body: dict = Body(...)):
    if not user_packs.set_pack(pack_id, enabled=body.get("enabled"), start=body.get("start")):
        raise HTTPException(status_code=404, detail="no such user pack")
    return {"ok": True, "id": pack_id}
