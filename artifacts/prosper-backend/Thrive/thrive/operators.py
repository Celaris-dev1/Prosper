"""Operators + sessions (design section 16, assessment 2.10).

Real auth (revocable bearer-token sessions), not shared secrets. Operator
role gates *who* can act; tool permission tiers gate *whether an action
needs approval* — orthogonal checks.
"""
from __future__ import annotations

from datetime import timedelta

from .ids import iso, new_id, new_token, utcnow


class Operators:
    SESSION_HOURS = 24
    FRESH_ASSURANCE_MINUTES = 5

    def __init__(self, store, settings):
        self.store = store
        self.settings = settings

    def bootstrap(self) -> dict:
        n = self.store.one("SELECT COUNT(*) AS c FROM operators")
        if n and n["c"]:
            return self.store.one(
                "SELECT * FROM operators WHERE role='admin' LIMIT 1")
        tok = self.settings.bootstrap_admin_token or new_token()
        admin = self.store.insert("operators", {
            "name": "root", "role": "admin",
            "max_permission_tier": "act_physical",
            "can_manage_operators": 1, "can_edit_identity": 1,
            "can_approve_physical": 1, "active": 1,
            "created_at": iso(),
        })
        self.store.set_setting("bootstrap_admin_token", tok)
        self.store.audit("system", "auth", "bootstrap_admin",
                         "operator", admin["id"])
        return {**admin, "_token": tok}

    def create(self, name: str, role: str, actor: dict,
               can_approve_physical: bool = False) -> dict:
        if not actor.get("can_manage_operators"):
            raise PermissionError("only admins manage operators")
        if role not in ("admin", "standard", "restricted"):
            raise ValueError(role)
        tier = {"admin": "act_physical",
                "standard": "act_reversible",
                "restricted": "read"}[role]
        row = self.store.insert("operators", {
            "name": name, "role": role,
            "max_permission_tier": tier,
            "can_manage_operators": 1 if role == "admin" else 0,
            "can_edit_identity": 1 if role in ("admin",) else 0,
            "can_approve_physical":
                1 if role == "admin" and can_approve_physical else 0,
            "active": 1, "created_at": iso(),
        })
        return self._safe(row)

    @staticmethod
    def _safe(op_row: dict) -> dict:
        return {k: v for k, v in op_row.items()}

    def get_by_token(self, token: str) -> dict | None:
        sess = self.resolve_session(token)
        if not sess:
            return None
        op = self.store.one("SELECT * FROM operators WHERE id=? AND "
                            "active=1", (sess["operator_id"],))
        return op

    # -- sessions ----------------------------------------------------------

    def issue_session(self, operator_id: str, hours: int =
                      SESSION_HOURS) -> str:
        tok = new_token()
        self.store.insert("sessions", {
            "token": tok, "operator_id": operator_id,
            "created_at": iso(),
            "expires_at": iso(utcnow() + timedelta(hours=hours)),
        })
        return tok

    def resolve_session(self, token: str) -> dict | None:
        s = self.store.one("SELECT * FROM sessions WHERE token=?",
                           (token,))
        if not s or s["revoked"]:
            return None
        from .kernel.store import datetime_fromiso
        if utcnow() >= datetime_fromiso(s["expires_at"]):
            return None
        return s

    def revoke_session(self, token: str) -> bool:
        s = self.store.one("SELECT * FROM sessions WHERE token=?",
                           (token,))
        if not s:
            return False
        self.store.execute("UPDATE sessions SET revoked=1 WHERE token=?",
                           (token,))
        return True

    def fresh_assurance(self, session: dict) -> bool:
        """High-assurance window for act_physical confirm steps."""
        fa = session.get("fresh_assurance_until")
        if not fa:
            return False
        from .kernel.store import datetime_fromiso
        return utcnow() < datetime_fromiso(fa)

    def elevate_assurance(self, token: str, minutes: int =
                          FRESH_ASSURANCE_MINUTES) -> dict:
        sess = self.resolve_session(token)
        if not sess:
            raise PermissionError("no active session")
        until = iso(utcnow() + timedelta(minutes=minutes))
        self.store.execute(
            "UPDATE sessions SET fresh_assurance_until=? WHERE token=?",
            (until, token))
        self.store.audit(sess["operator_id"], "auth",
                         "elevate_assurance",
                         detail={"until": until})
        return {"fresh_assurance_until": until}
