"""
API Conformance — Phase 9: Universal API Layer
===============================================
Validates live API responses against the registered OpenAPI spec's
response schema. Records pass/fail in api_trust.
"""
from __future__ import annotations
import json
import os
from typing import Any, Optional


def _get_response_schema(openapi_spec: dict, path: str, method: str, status: str = "200") -> Optional[dict]:
    """Extract the JSON schema for a given endpoint response from an OpenAPI spec."""
    paths = openapi_spec.get("paths", {})
    endpoint = paths.get(path, {})
    op = endpoint.get(method.lower(), {})
    responses = op.get("responses", {})
    resp = responses.get(status, responses.get("default", {}))
    content = resp.get("content", {})
    for mime, schema_wrap in content.items():
        if "json" in mime:
            return schema_wrap.get("schema")
    return None


def _validate_against_schema(data: Any, schema: dict, definitions: dict = None) -> list[str]:
    """Lightweight JSON Schema validator. Returns list of violations (empty = pass)."""
    errors: list[str] = []
    definitions = definitions or {}

    if "$ref" in schema:
        ref = schema["$ref"].split("/")[-1]
        schema = definitions.get(ref, {})

    schema_type = schema.get("type")
    if schema_type == "object":
        if not isinstance(data, dict):
            errors.append(f"Expected object, got {type(data).__name__}")
            return errors
        required = schema.get("required", [])
        props = schema.get("properties", {})
        for field in required:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        for key, val in data.items():
            if key in props:
                sub_errors = _validate_against_schema(val, props[key], definitions)
                errors.extend(f"{key}.{e}" for e in sub_errors)
    elif schema_type == "array":
        if not isinstance(data, list):
            errors.append(f"Expected array, got {type(data).__name__}")
        else:
            items_schema = schema.get("items", {})
            for i, item in enumerate(data[:5]):  # check first 5
                sub_errors = _validate_against_schema(item, items_schema, definitions)
                errors.extend(f"[{i}].{e}" for e in sub_errors)
    elif schema_type == "string" and not isinstance(data, str):
        errors.append(f"Expected string, got {type(data).__name__}")
    elif schema_type == "integer" and not isinstance(data, int):
        errors.append(f"Expected integer, got {type(data).__name__}")
    elif schema_type == "number" and not isinstance(data, (int, float)):
        errors.append(f"Expected number, got {type(data).__name__}")
    elif schema_type == "boolean" and not isinstance(data, bool):
        errors.append(f"Expected boolean, got {type(data).__name__}")

    return errors


def check_response(
    api_name: str,
    openapi_spec: Optional[dict],
    path: str,
    method: str,
    status_code: int,
    response_body: Any,
) -> tuple[bool, list[str]]:
    """
    Validate response_body against OpenAPI spec.
    Returns (schema_ok, violations).
    """
    if not openapi_spec:
        return True, []

    schema = _get_response_schema(openapi_spec, path, method, str(status_code))
    if not schema:
        return True, []

    defs = openapi_spec.get("components", {}).get("schemas", {})
    errors = _validate_against_schema(response_body, schema, defs)

    # Record in trust tracker
    try:
        from core.api_trust import record_call
        record_call(api_name, success=True, schema_ok=len(errors) == 0)
    except Exception:
        pass

    return len(errors) == 0, errors
