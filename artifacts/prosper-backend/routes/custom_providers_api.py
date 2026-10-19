"""Custom LLM providers: a user adds their own base URL, API key, model and protocol (OpenAI or Anthropic).

    GET    /api/providers/custom                 -> the user's providers (keys masked)
    POST   /api/providers/custom                 -> add one; a real test call runs first and the provider is saved only when it answers
    POST   /api/providers/custom/{name}/test     -> test an existing one
    DELETE /api/providers/custom/{name}          -> remove one
    POST   /api/providers/prosper-local          -> register the optional local Prosper model (scripts/prosper_model/serve.py) as `prosper-local`
"""
import time
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core import custom_providers

router = APIRouter()


class NewProvider(BaseModel):
    name: str
    base_url: str
    api_key: str
    model: str
    protocol: str = "openai"
    slots: int = 4
    max_prompt_tokens: int = 0
    skip_test: bool = False


async def _ping(provider: str, base_url: str, model: str, key: str) -> dict:
    from core import llm
    caller = llm._caller_for(provider)
    t0 = time.time()
    try:
        content, tokens = await caller(key=key, base_url=base_url, model=model, messages=[{"role": "user", "content": "Reply with the word pong."}],
                                       temperature=0.0, max_tokens=32, json_mode=False, timeout=45)
        return {"ok": True, "seconds": round(time.time() - t0, 2), "reply": (content or "")[:60]}
    except Exception as e:
        return {"ok": False, "seconds": round(time.time() - t0, 2), "error": str(e)[:300]}


@router.get("/custom")
async def list_custom():
    return {"providers": custom_providers.listing(), "protocols": list(custom_providers.PROTOCOLS)}


@router.post("/custom")
async def add_custom(p: NewProvider):
    name, protocol = p.name.strip().lower(), p.protocol.strip().lower()
    why = custom_providers.validate(name, p.base_url, p.api_key, p.model, protocol)
    if why:
        raise HTTPException(status_code=400, detail=why)
    result: Optional[dict] = None
    if not p.skip_test:
        # test before saving: a wrong key or URL is reported now instead of failing the first build
        from core import llm
        caller = llm._try_call_anthropic if protocol == "anthropic" else llm._try_call
        base = custom_providers._clean_base(p.base_url, protocol)
        t0 = time.time()
        try:
            content, _ = await caller(key=p.api_key.split(",")[0].strip(), base_url=base, model=p.model.strip(),
                                      messages=[{"role": "user", "content": "Reply with the word pong."}],
                                      temperature=0.0, max_tokens=32, json_mode=False, timeout=45)
            result = {"ok": True, "seconds": round(time.time() - t0, 2), "reply": (content or "")[:60]}
        except Exception as e:
            raise HTTPException(status_code=422, detail=f"test call failed, nothing saved: {str(e)[:300]}")
    custom_providers.add(name, p.base_url, p.api_key, p.model, protocol, p.slots, p.max_prompt_tokens)
    return {"saved": True, "name": name, "test": result}


@router.post("/custom/{name}/test")
async def test_custom(name: str):
    for n, base, model, keys in custom_providers.attempts():
        if n == name:
            return await _ping(n, base, model, keys[0])
    raise HTTPException(status_code=404, detail="no such provider")


@router.delete("/custom/{name}")
async def delete_custom(name: str):
    if not custom_providers.remove(name):
        raise HTTPException(status_code=404, detail="no such provider")
    return {"removed": name}


PROSPER_LOCAL_URL = "http://127.0.0.1:8081/v1"
# The small model was trained on a 2048-token window and its server refuses prompts past about 6k tokens. Declaring the limit here makes the
# router leave it out of bigger requests up front; a 413 from the server would instead park the provider for every later call.
LOCAL_MAX_PROMPT_TOKENS = 6000


class LocalModel(BaseModel):
    base_url: str = PROSPER_LOCAL_URL
    skip_test: bool = False


@router.post("/prosper-local")
async def register_prosper_local(p: LocalModel = LocalModel()):
    """One click for the optional local model: a custom provider `prosper-local` that points at the user's own
    `scripts/prosper_model/serve.py`. The server needs no key, so a placeholder is stored. The real test call runs first, so a
    server that is not running is reported here instead of failing the first build."""
    try:
        return await add_custom(NewProvider(name="prosper-local", base_url=p.base_url, api_key="local", model="prosper-2b",
                                            slots=1, max_prompt_tokens=LOCAL_MAX_PROMPT_TOKENS, skip_test=p.skip_test))
    except HTTPException as e:
        if e.status_code == 422:
            raise HTTPException(status_code=422, detail="The local Prosper model is not answering at " + p.base_url
                                + ". Start it with: python scripts/prosper_model/serve.py --adapter <folder>. " + str(e.detail))
        raise
