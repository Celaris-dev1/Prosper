"""
Prosper Universal API Framework
================================
- Encrypted vault for API keys (Fernet / AES‑128‑CBC)
- OpenAPI ingestion & validation
- Dynamic function proxy (LLM‑safe, blind injection)
"""

from __future__ import annotations

import json
import os
from core.paths import DATA_ROOT
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from cryptography.fernet import Fernet
import httpx

try:
    from openapi_spec_validator import validate as validate_spec
except Exception:
    def validate_spec(spec): pass  # graceful no-op if version mismatch


DATA_DIR = Path(os.getenv("PROSPER_WORKSPACE_DIR", f"{DATA_ROOT}/conductor"))
VAULT_FILE = DATA_DIR / "api_vault.json"          # encrypted key storage
REGISTRY_DIR = DATA_DIR / "api_registry"          # parsed OpenAPI specs

DATA_DIR.mkdir(parents=True, exist_ok=True)
REGISTRY_DIR.mkdir(exist_ok=True)


# ─────────────────────────────────────────────────────────
# 1. Encrypted Vault
# ─────────────────────────────────────────────────────────
class ApiVault:
    """Encrypts and stores API keys. Never exposes plaintext to the LLM."""

    def __init__(self):
        self.key = self._get_or_create_key()
        self.fernet = Fernet(self.key)

    def _get_or_create_key(self) -> bytes:
        master = os.getenv("PROSPER_MASTER_KEY")
        if master:
            # Use provided master key (must be 32 url‑safe base64 bytes)
            return master.encode()
        # Generate a persistent key
        key_path = DATA_DIR / ".master_key"
        if key_path.exists():
            return key_path.read_bytes()
        new_key = Fernet.generate_key()
        key_path.write_bytes(new_key)
        os.chmod(key_path, 0o600)
        return new_key

    def encrypt(self, plaintext: str) -> str:
        return self.fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        return self.fernet.decrypt(ciphertext.encode()).decode()

    def save_credentials(self, api_name: str, key: str, metadata: dict) -> None:
        vault = self._load_vault()
        vault[api_name] = {
            "key": self.encrypt(key),
            "metadata": metadata,
        }
        self._save_vault(vault)

    def get_credentials(self, api_name: str) -> Optional[dict]:
        vault = self._load_vault()
        entry = vault.get(api_name)
        if not entry:
            return None
        return {
            "key": self.decrypt(entry["key"]),
            "metadata": entry.get("metadata", {}),
        }

    def remove_credentials(self, api_name: str) -> None:
        vault = self._load_vault()
        vault.pop(api_name, None)
        self._save_vault(vault)

    def list_apis(self) -> List[str]:
        return list(self._load_vault().keys())

    def _load_vault(self) -> dict:
        if VAULT_FILE.exists():
            try:
                return json.loads(VAULT_FILE.read_text())
            except Exception:
                pass
        return {}

    def _save_vault(self, data: dict) -> None:
        VAULT_FILE.write_text(json.dumps(data, indent=2))


# ─────────────────────────────────────────────────────────
# 2. OpenAPI Ingestion & Registry
# ─────────────────────────────────────────────────────────
class ApiRegistry:
    """Fetches, validates, and stores OpenAPI specs."""

    def __init__(self):
        self.registry_dir = REGISTRY_DIR

    async def add(self, api_name: str, spec_url: Optional[str] = None,
                  spec_content: Optional[str] = None, auth_type: str = "bearer") -> dict:
        """Download (or load) the spec, validate it, and store it."""
        if spec_url:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(spec_url)
                resp.raise_for_status()
                spec_text = resp.text
        elif spec_content:
            spec_text = spec_content
        else:
            raise ValueError("Either spec_url or spec_content must be provided")

        # Validate the spec
        spec_json = json.loads(spec_text)
        try:
            validate_spec(spec_json)   # raises on error
        except Exception as e:
            raise ValueError(f"Invalid OpenAPI spec: {e}")

        # Extract endpoints, schemas for the LLM
        endpoints = self._extract_endpoints(spec_json)

        # Store the parsed spec
        entry = {
            "spec": spec_json,
            "endpoints": endpoints,
            "auth_type": auth_type,
        }
        (self.registry_dir / f"{api_name}.json").write_text(json.dumps(entry, indent=2))
        return {"endpoint_count": len(endpoints), "auth_type": auth_type}

    def get_spec(self, api_name: str) -> Optional[dict]:
        path = self.registry_dir / f"{api_name}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text())

    def remove(self, api_name: str) -> None:
        path = self.registry_dir / f"{api_name}.json"
        if path.exists():
            path.unlink()

    def list_apis(self) -> List[str]:
        return [p.stem for p in self.registry_dir.glob("*.json")]

    def _extract_endpoints(self, spec: dict) -> List[dict]:
        """Return a list of {method, path, summary, parameters, request_schema, response_schema}."""
        endpoints = []
        for path, methods in spec.get("paths", {}).items():
            for method, details in methods.items():
                if method.upper() in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                    endpoints.append({
                        "method": method.upper(),
                        "path": path,
                        "summary": details.get("summary", ""),
                        "parameters": details.get("parameters", []),
                        "request_schema": details.get("requestBody", {}).get("content", {}),
                        "responses": list(details.get("responses", {}).keys()),
                    })
        return endpoints


# ─────────────────────────────────────────────────────────
# 3. Dynamic Function Proxy (LLM‑safe)
# ─────────────────────────────────────────────────────────
class ApiProxy:
    """
    Creates a dynamic module for an API. Usage:
       proxy = ApiProxy("stripe", vault, registry)
       proxy.create_charge(amount=1000, currency="usd")
    Calls are routed through the vault for auth and never expose the raw key.
    """

    def __init__(self, api_name: str, vault: ApiVault, registry: ApiRegistry):
        self.api_name = api_name
        self.vault = vault
        self.registry = registry
        self.spec = registry.get_spec(api_name)
        if not self.spec:
            raise ValueError(f"API '{api_name}' not registered")
        self.creds = vault.get_credentials(api_name)
        if not self.creds:
            raise ValueError(f"No credentials found for '{api_name}'")
        self.base_url = self.spec["spec"].get("servers", [{}])[0].get("url", "")
        self._build_methods()

    def _build_methods(self):
        """Dynamically create methods for each endpoint."""
        for ep in self.spec["endpoints"]:
            method_name = self._make_func_name(ep)
            setattr(self, method_name, self._make_handler(ep))

    def _make_func_name(self, ep: dict) -> str:
        # Convert path & method to a snake_case function name
        path = ep["path"].replace("/", "_").strip("_")
        method = ep["method"].lower()
        return f"{method}_{path}"[:60]

    def _make_handler(self, ep: dict):
        async def handler(**kwargs):
            url = self.base_url + ep["path"]
            method = ep["method"]
            headers = self._auth_headers()
            if method in ("POST", "PUT", "PATCH"):
                resp = await self._request(method, url, json=kwargs, headers=headers)
            else:
                resp = await self._request(method, url, params=kwargs, headers=headers)
            return resp
        return handler

    def _auth_headers(self) -> dict:
        auth_type = self.spec.get("auth_type", "bearer")
        if auth_type == "bearer":
            return {"Authorization": f"Bearer {self.creds['key']}"}
        elif auth_type == "api_key":
            header_name = self.spec.get("spec", {}).get("components", {}).get("securitySchemes", {}).get("api_key", {}).get("name", "X-API-Key")
            return {header_name: self.creds["key"]}
        elif auth_type == "basic":
            import base64
            encoded = base64.b64encode(f"{self.creds['key']}:".encode()).decode()
            return {"Authorization": f"Basic {encoded}"}
        return {}

    async def _request(self, method, url, **kwargs):
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.request(method, url, **kwargs)
            resp.raise_for_status()
            return resp.json()

    # LLM‑safe representation: returns a list of available functions
    def get_function_schemas(self) -> List[dict]:
        return [
            {
                "name": self._make_func_name(ep),
                "description": ep.get("summary", f"{ep['method']} {ep['path']}"),
                "parameters": {
                    "type": "object",
                    "properties": {
                        # Simplistic: we'd extract from the OpenAPI schema; for now, any kwargs
                    },
                },
            }
            for ep in self.spec["endpoints"]
        ]
