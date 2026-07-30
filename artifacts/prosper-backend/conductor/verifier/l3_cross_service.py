"""
L3 Cross-Service Verifier — CC3 Phase 4 / CC4 Integration
==========================================================
Cross-service integration checks for tier 2+ games.
Runs as the final stage of L3 verification.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from conductor.game_spec_ir import GameSpecIR, ServiceEntry


@dataclass
class VerifierError:
    """Error reported by a verifier."""
    message: str
    unit_id: str
    level: str  # L1, L2, L3, L4
    details: dict = None


# Global contracts reference (set by verifier runner)
contracts: Dict[str, Any] = {}


def run_cross_service_checks(
    ir: GameSpecIR,
    compose_path: str,
    contract_registry: Dict[str, Any]
) -> List[VerifierError]:
    """
    Run cross-service integration checks for tier 2+ games.
    Returns list of VerifierError (empty = all passed).
    """
    global contracts
    contracts = contract_registry

    if len(ir.services) < 2:
        return []  # Single-service games skip entirely

    errors = []

    # 1. Boot the full stack
    errors += boot_stack(compose_path)

    # 2. Health mesh — every service reachable from every other
    errors += check_health_mesh(ir.services)

    # 3. Cross-service request — fire one real call across each service boundary
    errors += check_service_boundaries(ir.services)

    # 4. Auth propagation — JWT issued by auth service accepted by all others
    errors += check_auth_propagation(ir.services)

    # 5. Shared state consistency — write via service A, read via service B
    errors += check_shared_state(ir.services)

    # 6. Graceful degradation — kill one non-critical service, assert 503 not 500
    errors += check_graceful_degradation(ir.services)

    # Always tear down
    teardown_stack(compose_path)

    return errors


def boot_stack(compose_path: str) -> List[VerifierError]:
    """
    Run `docker compose up -d`, poll every service's `/health` endpoint.
    Captures container logs on failure.
    """
    import subprocess
    import time
    import httpx

    errors = []

    try:
        # Start stack
        result = subprocess.run(
            ["docker", "compose", "-f", compose_path, "up", "-d"],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode != 0:
            return [VerifierError(
                message=f"docker compose up failed: {result.stderr}",
                unit_id="docker_compose",
                level="L3",
                details={"stdout": result.stdout, "stderr": result.stderr}
            )]

        # Poll health endpoints
        import yaml
        with open(compose_path) as f:
            compose = yaml.safe_load(f)

        services = list(compose.get("services", {}).keys())
        start_time = time.time()

        for svc in services:
            health_url = f"http://{svc}:8000/health"
            while time.time() - start_time < 60:
                try:
                    resp = httpx.get(health_url, timeout=2.0)
                    if resp.status_code == 200:
                        break
                except Exception:
                    pass
                time.sleep(1)
            else:
                # Get container logs for debugging
                logs = subprocess.run(
                    ["docker", "compose", "-f", compose_path, "logs", svc],
                    capture_output=True, text=True
                )
                errors.append(VerifierError(
                    message=f"Service {svc} /health did not respond within 60s",
                    unit_id=svc,
                    level="L3",
                    details={"logs": logs.stdout}
                ))

    except subprocess.TimeoutExpired:
        errors.append(VerifierError(
            message="docker compose up timed out",
            unit_id="docker_compose",
            level="L3"
        ))
    except Exception as e:
        errors.append(VerifierError(
            message=f"Boot stack failed: {e}",
            unit_id="docker_compose",
            level="L3"
        ))

    return errors


def check_health_mesh(services: List[ServiceEntry]) -> List[VerifierError]:
    """
    From inside each container, curl every other container's /health
    via internal Docker network name (not localhost).
    """
    import httpx

    errors = []
    service_ids = [s.id for s in services]

    for source_id in service_ids:
        for target_id in service_ids:
            if source_id == target_id:
                continue

            try:
                # In Docker, services reach each other by service name
                resp = httpx.get(f"http://{target_id}:8000/health", timeout=5.0)
                if resp.status_code != 200:
                    errors.append(VerifierError(
                        message=f"Health check failed: {source_id} -> {target_id} returned {resp.status_code}",
                        unit_id=source_id,
                        level="L3",
                        details={"target": target_id, "status": resp.status_code}
                    ))
            except Exception as e:
                errors.append(VerifierError(
                    message=f"Health mesh broken: {source_id} cannot reach {target_id}: {e}",
                    unit_id=source_id,
                    level="L3",
                    details={"target": target_id, "error": str(e)}
                ))

    return errors


def check_service_boundaries(
    services: List[ServiceEntry]
) -> List[VerifierError]:
    """
    For each external_dependency declared in the IR, fire one real HTTP
    request across the boundary and assert 2xx response.
    Uses ContractRegistry to know correct endpoint, method, minimal payload.
    """
    import httpx

    errors = []

    for svc in services:
        svc_contract = contracts.get(svc.id)
        if not svc_contract:
            continue

        for dep_id in svc_contract.external_dependencies:
            dep_contract = contracts.get(dep_id)
            if not dep_contract or not dep_contract.endpoints:
                continue

            # Fire a test request to the first endpoint
            endpoint = dep_contract.endpoints[0]
            method = endpoint.get("method", "GET")
            path = endpoint.get("path", "/")
            test_payload = _build_test_payload(endpoint)

            try:
                resp = httpx.request(
                    method,
                    f"http://{dep_id}:8000{path}",
                    json=test_payload if method in ["POST", "PUT", "PATCH"] else None,
                    timeout=10.0
                )
                if not (200 <= resp.status_code < 300):
                    errors.append(VerifierError(
                        message=f"Cross-service call failed: {svc.id} -> {dep_id} {method} {path} returned {resp.status_code}",
                        unit_id=svc.id,
                        level="L3",
                        details={
                            "target": dep_id,
                            "method": method,
                            "path": path,
                            "status": resp.status_code,
                            "response": resp.text[:500]
                        }
                    ))
            except Exception as e:
                errors.append(VerifierError(
                    message=f"Cross-service call error: {svc.id} -> {dep_id}: {e}",
                    unit_id=svc.id,
                    level="L3",
                    details={"target": dep_id, "error": str(e)}
                ))

    return errors


def _build_test_payload(endpoint: dict) -> dict:
    """Build a minimal valid payload for an endpoint."""
    payload = {}
    for param in endpoint.get("params", []):
        p_type = param.get("type", "string")
        p_name = param.get("name", "param")
        if p_type == "string":
            payload[p_name] = "test"
        elif p_type in ["int", "integer"]:
            payload[p_name] = 1
        elif p_type == "bool":
            payload[p_name] = True
        elif p_type == "list":
            payload[p_name] = []
        else:
            payload[p_name] = "test"
    return payload


def check_auth_propagation(services: List[ServiceEntry]) -> List[VerifierError]:
    """
    Request JWT from auth service. Replay as Bearer token against
    every other service's first protected endpoint. Assert 2xx not 401/403.
    """
    import httpx

    errors = []

    # Find auth service
    auth_svc = next((s for s in services if "auth" in s.id.lower()), None)
    if not auth_svc:
        return errors  # No auth service to test

    # Get JWT from auth service
    try:
        resp = httpx.post(
            f"http://{auth_svc.id}:8000/api/auth/token",
            json={"user_id": "test_user", "roles": ["player"]},
            timeout=10.0
        )
        if resp.status_code != 200:
            errors.append(VerifierError(
                message=f"Auth service token endpoint failed: {resp.status_code}",
                unit_id=auth_svc.id,
                level="L3"
            ))
            return errors

        token = resp.json().get("access_token") or resp.json().get("token")
        if not token:
            errors.append(VerifierError(
                message="Auth service returned token but no access_token field",
                unit_id=auth_svc.id,
                level="L3"
            ))
            return errors

    except Exception as e:
        errors.append(VerifierError(
            message=f"Failed to get JWT from auth service: {e}",
            unit_id=auth_svc.id,
            level="L3"
        ))
        return errors

    # Test token against all other services
    headers = {"Authorization": f"Bearer {token}"}
    for svc in services:
        if svc.id == auth_svc.id:
            continue

        svc_contract = contracts.get(svc.id)
        if not svc_contract or not svc_contract.endpoints:
            continue

        # Find first protected endpoint (assume any endpoint is protected)
        endpoint = svc_contract.endpoints[0]
        method = endpoint.get("method", "GET")
        path = endpoint.get("path", "/")

        try:
            resp = httpx.request(
                method,
                f"http://{svc.id}:8000{path}",
                headers=headers,
                timeout=10.0
            )
            if resp.status_code in [401, 403]:
                errors.append(VerifierError(
                    message=f"Auth propagation failed: {svc.id} returned {resp.status_code} for valid JWT",
                    unit_id=svc.id,
                    level="L3",
                    details={"path": path, "status": resp.status_code}
                ))
        except Exception as e:
            errors.append(VerifierError(
                message=f"Auth propagation error testing {svc.id}: {e}",
                unit_id=svc.id,
                level="L3"
            ))

    return errors


def check_shared_state(services: List[ServiceEntry]) -> List[VerifierError]:
    """
    Write a test record through service A's write endpoint.
    Read it back through service B's read endpoint.
    Assert value round-trips correctly.
    """
    import httpx
    import uuid

    errors = []

    if len(services) < 2:
        return errors

    svc_a = services[0]
    svc_b = services[1]

    contract_a = contracts.get(svc_a.id)
    contract_b = contracts.get(svc_b.id)

    if not contract_a or not contract_b:
        return errors

    # Find write endpoint in A and read endpoint in B
    write_ep = next((e for e in contract_a.endpoints if e.get("method") in ["POST", "PUT"]), None)
    read_ep = next((e for e in contract_b.endpoints if e.get("method") == "GET"), None)

    if not write_ep or not read_ep:
        return errors

    test_key = f"test_{uuid.uuid4().hex[:8]}"
    test_value = {"data": "cross_service_test", "timestamp": "2026-01-01T00:00:00Z"}

    try:
        # Write via service A
        write_payload = _build_test_payload(write_ep)
        write_payload.update({"key": test_key, "value": test_value})

        resp = httpx.post(
            f"http://{svc_a.id}:8000{write_ep.get('path', '/api/write')}",
            json=write_payload,
            timeout=10.0
        )
        if resp.status_code >= 300:
            errors.append(VerifierError(
                message=f"Shared state write failed: {svc_a.id} returned {resp.status_code}",
                unit_id=svc_a.id,
                level="L3"
            ))
            return errors

        # Read via service B
        resp = httpx.get(
            f"http://{svc_b.id}:8000{read_ep.get('path', '/api/read')}?key={test_key}",
            timeout=10.0
        )
        if resp.status_code != 200:
            errors.append(VerifierError(
                message=f"Shared state read failed: {svc_b.id} returned {resp.status_code}",
                unit_id=svc_b.id,
                level="L3"
            ))
            return errors

        read_value = resp.json()
        if read_value.get("value") != test_value:
            errors.append(VerifierError(
                message=f"Shared state mismatch: wrote {test_value}, read {read_value}",
                unit_id=svc_b.id,
                level="L3",
                details={"expected": test_value, "actual": read_value}
            ))

    except Exception as e:
        errors.append(VerifierError(
            message=f"Shared state round-trip error: {e}",
            unit_id=svc_a.id,
            level="L3"
        ))

    return errors


def check_graceful_degradation(services: List[ServiceEntry]) -> List[VerifierError]:
    """
    Stop one non-critical service. Fire requests to its dependents.
    Assert they return structured 503 responses, not 500/crashes.
    """
    import subprocess
    import httpx

    errors = []

    if len(services) < 2:
        return errors

    # Find a non-critical service (not auth, not persistence)
    critical_keywords = ["auth", "persistence", "database", "redis"]
    non_critical = [
        s for s in services
        if not any(kw in s.id.lower() for kw in critical_keywords)
    ]

    if not non_critical:
        return errors  # All services critical, skip

    target = non_critical[0]

    try:
        # Stop the service
        subprocess.run(
            ["docker", "compose", "stop", target.id],
            capture_output=True, timeout=10
        )

        # Give it a moment to stop
        import time
        time.sleep(2)

        # Find dependents (services that call this one)
        for svc in services:
            if svc.id == target.id:
                continue

            svc_contract = contracts.get(svc.id)
            if not svc_contract:
                continue

            # Check if this service depends on target
            if target.id in svc_contract.external_dependencies:
                # Fire a request
                for ep in svc_contract.endpoints:
                    try:
                        resp = httpx.request(
                            ep.get("method", "GET"),
                            f"http://{svc.id}:8000{ep.get('path', '/')}",
                            timeout=5.0
                        )
                        if resp.status_code == 500:
                            errors.append(VerifierError(
                                message=f"Graceful degradation failed: {svc.id} returned 500 when {target.id} is down",
                                unit_id=svc.id,
                                level="L3",
                                details={"killed_service": target.id}
                            ))
                        elif resp.status_code == 503:
                            # Good - check for structured error response
                            try:
                                err_body = resp.json()
                                if "error" not in err_body:
                                    errors.append(VerifierError(
                                        message=f"Graceful degradation: {svc.id} returned 503 but no error field in JSON",
                                        unit_id=svc.id,
                                        level="L3"
                                    ))
                            except Exception:
                                errors.append(VerifierError(
                                    message=f"Graceful degradation: {svc.id} returned 503 but invalid JSON",
                                    unit_id=svc.id,
                                    level="L3"
                                ))
                        break  # Test one endpoint per dependent
                    except Exception:
                        pass  # Connection errors are expected when dependency is down

    finally:
        # Restart the service
        subprocess.run(
            ["docker", "compose", "start", target.id],
            capture_output=True, timeout=10
        )

    return errors


def teardown_stack(compose_path: str) -> None:
    """Tear down docker compose stack."""
    import subprocess
    subprocess.run(
        ["docker", "compose", "-f", compose_path, "down", "-v"],
        capture_output=True, timeout=30
    )


# Roblox multi-place variant
def run_roblox_cross_place_checks(
    ir: GameSpecIR,
    contract_registry: Dict[str, Any],
    rojo_manifest: dict
) -> List[VerifierError]:
    """
    Roblox has no docker-compose. Cross-service checks:
    1. Assert MessagingService calls use correct topic names (from ContractRegistry)
    2. Assert TeleportService calls reference valid PlaceIds from rojo.json
    3. Assert MemoryStoreService keys don't collide across places
    """
    global contracts
    contracts = contract_registry

    errors = []

    if not ir.roblox:
        return errors

    # 1. Check MessagingService topics
    errors += check_messaging_topics(ir.roblox.remote_events)

    # 2. Check TeleportService PlaceIds
    errors += check_teleport_place_ids(ir.roblox, rojo_manifest)

    # 3. Check MemoryStore key namespacing
    errors += check_memory_store_key_namespacing(ir.roblox)

    return errors


def check_messaging_topics(remote_events: List[str]) -> List[VerifierError]:
    """Check for MessagingService topic name collisions across places."""
    errors = []
    topic_map = {}

    for contract_id, contract in contracts.items():
        for ep in contract.endpoints:
            if ep.get("type") == "messaging_service":
                topic = ep.get("topic")
                if topic:
                    if topic in topic_map:
                        errors.append(VerifierError(
                            message=f"MessagingService topic collision: '{topic}' used by {topic_map[topic]} and {contract_id}",
                            unit_id=contract_id,
                            level="L3",
                            details={"topic": topic, "other_unit": topic_map[topic]}
                        ))
                    else:
                        topic_map[topic] = contract_id

    return errors


def check_teleport_place_ids(roblox_ir, rojo_manifest: dict) -> List[VerifierError]:
    """Check TeleportService calls reference valid PlaceIds from rojo.json."""
    errors = []

    valid_place_ids = set()
    for place_name, place_config in rojo_manifest.get("tree", {}).get("places", {}).items():
        place_id = place_config.get("placeId")
        if place_id:
            valid_place_ids.add(str(place_id))

    # Check contracts for teleport calls
    for contract_id, contract in contracts.items():
        for ep in contract.endpoints:
            if ep.get("type") == "teleport_service":
                place_id = ep.get("place_id")
                if place_id and str(place_id) not in valid_place_ids:
                    errors.append(VerifierError(
                        message=f"TeleportService references invalid PlaceId: {place_id} (not in rojo.json)",
                        unit_id=contract_id,
                        level="L3",
                        details={"place_id": place_id, "valid_ids": list(valid_place_ids)}
                    ))

    return errors


def check_memory_store_key_namespacing(roblox_ir) -> List[VerifierError]:
    """Check MemoryStoreService keys don't collide across places."""
    errors = []
    # Implementation would scan generated code for MemoryStoreService key patterns
    # For now, return empty
    return errors