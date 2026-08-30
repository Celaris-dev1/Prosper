"""Proactivity — deliberately narrow (design section 9).

Detection always runs (read-only); the proposed *response* carries the
tier/mode. dry_run executes nothing — logged to a review feed for
verdicts (correct/annoying/wrong). Promotion to live is evidence-based
(>=90% accuracy over >=15 events per trigger version) AND an explicit
manual flip by an admin. Never auto-promoted.
"""
from __future__ import annotations

import json
from datetime import timedelta

from .ids import iso, new_id, utcnow
from .kernel.store import datetime_fromiso


class Triggers:
    def __init__(self, store, settings):
        self.store = store
        self.settings = settings

    def register(self, name: str, detector_kind: str,
                 permission_tier: str = "read", mode: str = "dry_run",
                 cooldown_minutes: int = 60, domain: str = "general",
                 config: dict | None = None) -> dict:
        if mode not in ("dry_run", "live"):
            raise ValueError(mode)
        row = {
            "name": name, "detector_kind": detector_kind,
            "config_json": json.dumps(config or {}),
            "permission_tier": permission_tier, "mode": mode,
            "cooldown_minutes": cooldown_minutes, "domain": domain,
            "version": 1, "enabled": 1,
        }
        self.store.execute(
            "INSERT INTO triggers (name, detector_kind, config_json, "
            "permission_tier, mode, cooldown_minutes, domain, version, "
            "enabled) VALUES (?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET detector_kind=excluded."
            "detector_kind, config_json=excluded.config_json, "
            "permission_tier=excluded.permission_tier, mode=excluded."
            "mode, cooldown_minutes=excluded.cooldown_minutes",
            tuple(row.values()))
        return self.get(name)

    def get(self, name: str) -> dict | None:
        r = self.store.one("SELECT * FROM triggers WHERE name=?",
                           (name,))
        if r:
            r["config"] = json.loads(r.pop("config_json") or "{}")
        return r

    def list(self) -> list[dict]:
        out = []
        for r in self.store.query("SELECT * FROM triggers ORDER BY name"):
            r["config"] = json.loads(r.pop("config_json") or "{}")
            out.append(r)
        return out

    # -- detectors ---------------------------------------------------------

    def detect_calendar_conflicts(self) -> list[dict]:
        rows = self.store.query(
            "SELECT * FROM calendar_events ORDER BY start_ts")
        conflicts = []
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if b["start_ts"] < a["end_ts"] and \
                        a["start_ts"] < b["end_ts"]:
                    conflicts.append({
                        "type": "overlap",
                        "a": {"id": a["id"], "title": a["title"],
                              "start": a["start_ts"], "end": a["end_ts"]},
                        "b": {"id": b["id"], "title": b["title"],
                              "start": b["start_ts"], "end": b["end_ts"]},
                    })
        return conflicts

    def detect_deadlines_approaching(self, within_hours: float = 24.0) \
            -> list[dict]:
        soon = iso(utcnow() + timedelta(hours=within_hours))
        now = iso()
        rows = self.store.query(
            "SELECT * FROM calendar_events WHERE deadline_for IS NOT "
            "NULL AND start_ts >= ? AND start_ts <= ? ORDER BY start_ts",
            (now, soon))
        return [{"type": "deadline", "id": r["id"], "title": r["title"],
                 "deadline": r["start_ts"], "for": r["deadline_for"]}
                for r in rows]

    def detect_spaced_repetition(self, min_age_days: int = 7,
                                max_items: int = 3) -> list[dict]:
        """Find crystals that haven't been recalled in a while and
        surface them for the user to confirm or refute. Pure
        read-only detector; the proposed action is a chat event
        (no side effects until the user replies)."""
        from datetime import datetime, timezone, timedelta
        cutoff = (datetime.now(timezone.utc) -
                  timedelta(days=min_age_days)).isoformat()
        # crystals that haven't been retrieved since `cutoff`,
        # active, sorted by oldest retrieval first
        rows = self.store.query(
            "SELECT id, title, topic, content, last_retrieved_at, "
            "retrieval_count FROM memory_items WHERE active=1 "
            "AND (last_retrieved_at IS NULL OR last_retrieved_at < ?) "
            "ORDER BY COALESCE(last_retrieved_at, created_at) ASC "
            "LIMIT ?", (cutoff, max_items))
        return [{"type": "spaced_repetition",
                 "crystal_id": r["id"],
                 "title": r["title"],
                 "topic": r.get("topic", ""),
                 "snippet": (r.get("content") or "")[:240],
                 "last_retrieved_at": r.get("last_retrieved_at"),
                 "recall_count": r.get("retrieval_count", 0)}
                for r in rows]

    def _run_detector(self, t: dict) -> list[dict]:
        if t["detector_kind"] == "calendar-conflict":
            return self.detect_calendar_conflicts()
        if t["detector_kind"] == "deadline-approaching":
            hours = float(t.get("config", {}).get("within_hours", 24))
            return self.detect_deadlines_approaching(hours)
        if t["detector_kind"] == "spaced-repetition":
            cfg = t.get("config", {})
            return self.detect_spaced_repetition(
                min_age_days=int(cfg.get("min_age_days", 7)),
                max_items=int(cfg.get("max_items", 3)))
        return []

    # -- firing --------------------------------------------------------------

    def tick(self) -> list[dict]:
        fired = []
        for t in self.list():
            if not t["enabled"]:
                continue
            if t["last_fired_at"]:
                last = datetime_fromiso(t["last_fired_at"])
                if utcnow() - last < timedelta(
                        minutes=t["cooldown_minutes"]):
                    continue
            findings = self._run_detector(t)
            for f in findings:
                fired.append(self.fire(t, f))
        return fired

    def fire(self, trigger: dict, finding: dict) -> dict:
        proposed = {
            "proposal": (
                f"[{trigger['name']}] {finding.get('type')}: "
                + json.dumps(finding)[:300]),
            "tier_if_executed": trigger["permission_tier"],
            "would_execute": trigger["mode"] == "live",
        }
        ev = self.store.insert("trigger_events", {
            "trigger_name": trigger["name"],
            "trigger_version": trigger["version"],
            "fired_at": iso(),
            "payload_json": json.dumps(finding),
            "proposed_action_json": json.dumps(proposed),
            "executed": 1 if trigger["mode"] == "live" else 0,
        })
        self.store.execute(
            "UPDATE triggers SET last_fired_at=? WHERE name=?",
            (iso(), trigger["name"]))
        self.store.log("proactivity",
                       f"trigger {trigger['name']} fired "
                       f"({trigger['mode']})", detail=finding)
        # also surface into chat (every chat session gets a status
        # event so the user sees it inline, not just in the review
        # feed). The proposal is dry_run by default, so this is
        # strictly informational.
        try:
            svc = getattr(self, "svc", None)
            if svc is not None and getattr(svc, "chat", None) is not None:
                for sess in svc.store.list_chat_sessions(
                        operator_id="", include_archived=True) \
                        if False else svc.store.query(
                            "SELECT id, operator_id FROM chat_sessions "
                            "WHERE archived=0"):
                    txt = (f"⏰ {trigger['name']}: "
                           + (finding.get("title")
                              or finding.get("type", ""))
                           + (f" — {finding.get('snippet','')[:120]}"
                              if finding.get("snippet") else ""))
                    svc.chat.add_event(
                        sess["id"], "status", txt,
                        payload={"trigger": trigger["name"],
                                 "finding": finding,
                                 "mode": trigger["mode"]})
        except Exception:                          # noqa: BLE001
            pass
        return ev

    # -- verdicts + promotion -------------------------------------------------

    def verdict(self, event_id: str, verdict: str,
               by_operator_id: str) -> dict:
        if verdict not in ("correct", "annoying", "wrong"):
            raise ValueError(verdict)
        self.store.update("trigger_events", event_id, {
            "verdict": verdict, "verdict_at": iso(),
            "verdict_by": by_operator_id,
        })
        return self.store.one("SELECT * FROM trigger_events WHERE id=?",
                              (event_id,))

    def accuracy(self, trigger_name: str) -> dict:
        rows = self.store.query(
            "SELECT trigger_version AS version, verdict, COUNT(*) AS n "
            "FROM trigger_events WHERE trigger_name=? AND verdict IS NOT "
            "NULL GROUP BY trigger_version, verdict", (trigger_name,))
        by_version: dict = {}
        for r in rows:
            v = by_version.setdefault(r["version"],
                                      {"correct": 0, "annoying": 0,
                                       "wrong": 0, "total": 0})
            v[r["verdict"]] = v.get(r["verdict"], 0) + r["n"]
            v["total"] += r["n"]
        total_events = self.store.one(
            "SELECT COUNT(*) AS c FROM trigger_events WHERE "
            "trigger_name=?", (trigger_name,))["c"]
        out = {}
        for ver, v in by_version.items():
            accuracy = (v["correct"] / v["total"]) if v["total"] else 0.0
            out[str(ver)] = {
                **v, "accuracy": round(accuracy, 4),
                "meets_bar": (
                    v["total"] >= self.settings.promotion_min_events and
                    accuracy >= self.settings.promotion_min_accuracy),
            }
        return {"events_logged": total_events, "versions": out}

    def promote(self, trigger_name: str, actor: dict) -> dict:
        """Manual flip only; refuses unless the evidence bar is met.
        Any material change bumps the version back to dry_run."""
        if actor["role"] != "admin":
            raise PermissionError("only admins flip live")
        t = self.get(trigger_name)
        if not t:
            raise ValueError(trigger_name)
        acc = self.accuracy(trigger_name)
        ver_acc = acc["versions"].get(str(t["version"]), {})
        if not ver_acc.get("meets_bar"):
            raise PermissionError(
                f"promotion bar not met for v{t['version']}: needs >="
                f"{self.settings.promotion_min_events} events at >="
                f"{self.settings.promotion_min_accuracy:.0%} accuracy; "
                f"have {ver_acc.get('total', 0)} events at "
                f"{ver_acc.get('accuracy', 0):.2f}")
        self.store.execute(
            "UPDATE triggers SET mode='live' WHERE name=?",
            (trigger_name,))
        self.store.audit(actor["id"], "proactivity", "promote_live",
                         "trigger", trigger_name)
        return self.get(trigger_name)

    def demote(self, trigger_name: str, actor: dict) -> dict:
        """One-click rollback."""
        if actor["role"] != "admin":
            raise PermissionError("only admins roll back")
        self.store.execute(
            "UPDATE triggers SET mode='dry_run', enabled=1 WHERE name=?",
            (trigger_name,))
        return self.get(trigger_name)

    def revise(self, trigger_name: str, actor: dict,
               new_config: dict | None = None,
               new_cooldown: int | None = None) -> dict:
        """Material change => version bump => back to dry_run."""
        if actor["role"] != "admin":
            raise PermissionError("only admins revise triggers")
        t = self.get(trigger_name)
        if not t:
            raise ValueError(trigger_name)
        cfg = new_config if new_config is not None else t["config"]
        cd = new_cooldown if new_cooldown is not None else \
            t["cooldown_minutes"]
        self.store.execute(
            "UPDATE triggers SET version=version+1, config_json=?, "
            "cooldown_minutes=?, mode='dry_run' WHERE name=?",
            (json.dumps(cfg), cd, trigger_name))
        return self.get(trigger_name)

    def feed(self, limit: int = 200) -> list[dict]:
        rows = self.store.query(
            "SELECT * FROM trigger_events ORDER BY fired_at DESC LIMIT ?",
            (limit,))
        for r in rows:
            r["payload"] = json.loads(r.pop("payload_json") or "{}")
            r["proposed_action"] = json.loads(
                r.pop("proposed_action_json") or "{}")
        return rows
