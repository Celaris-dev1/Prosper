extends RefCounted
## Security schema and validation helpers for Celaris.
## This class mirrors security.schema.json and provides runtime checks.

const JWT_ALGORITHM := "RS256"
const JWT_ISSUER := "celaris-auth"
const JWT_AUDIENCE := "celaris-api"
const ACCESS_TOKEN_LIFETIME := 900
const REFRESH_TOKEN_LIFETIME := 604800

const ROLES := ["admin", "moderator", "player"]

const PERMISSIONS := {
	"admin": ["*"],
	"moderator": ["ship:read", "ship:write", "combat:engage", "user:read"],
	"player": ["ship:read", "ship:write", "combat:engage"]
}

const RATE_LIMITS := {
	"global": {"window_ms": 60000, "max_requests": 100},
	"auth": {"window_ms": 60000, "max_requests": 10},
	"combat": {"window_ms": 60000, "max_requests": 30}
}

## Check if a role has a specific permission.
static func has_permission(role: String, permission: String) -> bool:
	if not role in ROLES:
		return false
	var perms: Array = PERMISSIONS[role]
	if "*" in perms:
		return true
	return permission in perms

## Validate a JWT payload (simplified for demonstration).
static func validate_jwt_payload(payload: Dictionary) -> bool:
	if not payload.has("iss") or payload["iss"] != JWT_ISSUER:
		return false
	if not payload.has("aud") or payload["aud"] != JWT_AUDIENCE:
		return false
	if not payload.has("exp") or int(payload["exp"]) < Time.get_unix_time_from_system():
		return false
	return true

## Get rate limit for a specific endpoint group.
static func get_rate_limit(group: String) -> Dictionary:
	if group in RATE_LIMITS:
		return RATE_LIMITS[group]
	return RATE_LIMITS["global"]