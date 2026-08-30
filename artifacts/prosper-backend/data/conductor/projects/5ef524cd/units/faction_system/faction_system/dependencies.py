from fastapi import Depends, HTTPException, Header
import httpx
from .config import settings

async def get_current_player(authorization: str = Header(...)):
    """
    Validate JWT token with auth_server and return player_id.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    token = authorization.split(" ")[1]
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(
                f"{settings.auth_service_url}/validate",
                headers={"Authorization": f"Bearer {token}"}
            )
            if resp.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid token")
            data = resp.json()
            return data["player_id"]
        except httpx.RequestError:
            raise HTTPException(status_code=503, detail="Auth service unavailable")