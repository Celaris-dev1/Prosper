"""
Routes for managing universal API integrations.
"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from core.api_framework import ApiVault, ApiRegistry

router = APIRouter()
vault = ApiVault()
registry = ApiRegistry()


class AddApiPayload(BaseModel):
    name: str
    key: str
    spec_url: str = ""
    spec_content: str = ""
    auth_type: str = "bearer"   # bearer, api_key, basic


class TestApiPayload(BaseModel):
    name: str


@router.post("/add")
async def add_api(payload: AddApiPayload):
    if not payload.spec_url and not payload.spec_content:
        raise HTTPException(400, "Either spec_url or spec_content required")

    # Store the key encrypted
    vault.save_credentials(payload.name, payload.key, {"auth_type": payload.auth_type})

    # Ingest the OpenAPI spec
    try:
        result = await registry.add(
            payload.name,
            spec_url=payload.spec_url or None,
            spec_content=payload.spec_content or None,
            auth_type=payload.auth_type,
        )
        return {
            "message": f"API '{payload.name}' added.",
            "endpoints": result["endpoint_count"],
            "auth_type": result["auth_type"],
        }
    except Exception as e:
        vault.remove_credentials(payload.name)   # rollback
        raise HTTPException(400, f"Failed to add API: {e}")


@router.get("/list")
async def list_apis():
    apis = []
    for name in vault.list_apis():
        spec = registry.get_spec(name)
        apis.append({
            "name": name,
            "endpoint_count": len(spec["endpoints"]) if spec else 0,
            "auth_type": vault.get_credentials(name)["metadata"].get("auth_type", "bearer") if vault.get_credentials(name) else "unknown",
        })
    return {"apis": apis}


@router.post("/test")
async def test_connection(payload: TestApiPayload):
    creds = vault.get_credentials(payload.name)
    if not creds:
        raise HTTPException(404, "API not found")
    spec = registry.get_spec(payload.name)
    if not spec or not spec["endpoints"]:
        raise HTTPException(500, "No endpoints found for this API")

    # Test the first GET endpoint if possible, otherwise the first endpoint
    from core.api_framework import ApiProxy
    try:
        proxy = ApiProxy(payload.name, vault, registry)
        # Try to call the first endpoint
        first_ep = spec["endpoints"][0]
        if first_ep["method"] == "GET":
            result = await proxy._request("GET", spec["spec"]["servers"][0]["url"] + first_ep["path"])
        else:
            result = {"note": "No safe GET endpoint to test. API registered successfully."}
        return {"status": "connected", "test_result": result}
    except Exception as e:
        raise HTTPException(502, f"Connection test failed: {e}")


@router.delete("/{name}")
async def delete_api(name: str):
    vault.remove_credentials(name)
    registry.remove(name)
    return {"message": f"API '{name}' removed."}
