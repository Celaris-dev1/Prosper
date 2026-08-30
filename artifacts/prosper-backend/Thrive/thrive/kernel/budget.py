"""Atomic budgets (assessment 2.11, design section 14).

Reserve-before-spend with reconcile-after; soft limit pauses, hard ceiling
stops unconditionally (not overridable by one-tap approval), daily aggregate
cap guards the many-small-goals-add-up scenario.
"""
from __future__ import annotations

from ..ids import iso, new_id, utcnow


class HardCeiling(Exception):
    """Absolute, system-enforced stop. Not overridable via approval."""


class DailyCapReached(Exception):
    """Aggregate daily cap hit — no new billable work today."""


class SoftLimitReached(Exception):
    """Pause (not kill); operator extends-or-stops."""


class BudgetLedger:
    def __init__(self, store, settings):
        self.store = store
        self.settings = settings

    # -- queries ----------------------------------------------------------

    def goal_spent_usd(self, goal_id: str) -> float:
        row = self.store.one(
            "SELECT COALESCE(SUM(CASE WHEN status='reconciled' THEN "
            "actual_usd ELSE estimated_usd END),0) AS s "
            "FROM budget_reservations WHERE goal_id=? AND "
            "status IN ('reserved','reconciled')", (goal_id,))
        return round(row["s"], 6) if row else 0.0

    def goal_tokens(self, goal_id: str) -> int:
        row = self.store.one(
            "SELECT COALESCE(SUM(tokens),0) AS t FROM budget_reservations "
            "WHERE goal_id=?", (goal_id,))
        return int(row["t"]) if row else 0

    def today_spend_usd(self, operator_id: str | None = None) -> float:
        day = utcnow().date().isoformat()
        if operator_id:
            row = self.store.one(
                "SELECT COALESCE(SUM(CASE WHEN status='reconciled' THEN "
                "actual_usd ELSE estimated_usd END),0) AS s "
                "FROM budget_reservations WHERE substr(created_at,1,10)=? "
                "AND operator_id=?", (day, operator_id))
        else:
            row = self.store.one(
                "SELECT COALESCE(SUM(CASE WHEN status='reconciled' THEN "
                "actual_usd ELSE estimated_usd END),0) AS s "
                "FROM budget_reservations WHERE substr(created_at,1,10)=?",
                (day,))
        return round(row["s"], 6) if row else 0.0

    def goal_limits(self, goal: dict) -> tuple[float, float]:
        soft = goal.get("cost_limit_usd")
        soft = soft if soft is not None else \
            self.settings.max_cost_per_goal_usd
        hard = goal.get("hard_cost_ceiling_usd") or \
            self.settings.default_hard_cost_ceiling_usd
        return float(soft), float(hard)

    # -- reserve / reconcile ----------------------------------------------

    def check_preconditions(self, goal: dict, est_usd: float,
                            est_tokens: int = 0) -> None:
        """Raise before any spend happens. Called pre-LLM and pre-sandbox."""
        soft, hard = self.goal_limits(goal)
        spent = self.goal_spent_usd(goal["id"])
        tokens = self.goal_tokens(goal["id"])

        if spent + est_usd > hard:
            raise HardCeiling(
                f"hard ceiling ${hard:.2f} would be exceeded "
                f"(spent ${spent:.4f} + est ${est_usd:.4f})")
        if est_tokens and tokens + est_tokens > \
                self.settings.max_tokens_per_goal:
            raise HardCeiling(
                f"token cap {self.settings.max_tokens_per_goal} exceeded")
        day_cap = self.settings.max_cost_per_day_usd
        if self.today_spend_usd() + est_usd > day_cap:
            raise DailyCapReached(f"daily cap ${day_cap:.2f} reached")

    def reserve(self, goal: dict, kind: str, est_usd: float,
                est_tokens: int = 0, ref_id: str = "") -> dict:
        """Atomic-ish reserve: precondition check + insert under one lock."""
        with self.store._lock:
            self.check_preconditions(goal, est_usd, est_tokens)
            soft, _ = self.goal_limits(goal)
            new_total = self.goal_spent_usd(goal["id"]) + est_usd
            res = self.store.insert("budget_reservations", {
                "goal_id": goal["id"], "operator_id":
                    goal.get("created_by", ""),
                "kind": kind, "estimated_usd": round(est_usd, 6),
                "tokens": int(est_tokens), "status": "reserved",
                "ref_id": ref_id, "created_at": iso(),
            })
            if est_usd > 0 and new_total >= soft:
                # crossing the per-goal soft limit pauses the goal;
                # reservation stands so extend-or-stop can decide.
                raise SoftLimitReached(
                    f"soft limit ${soft:.2f} crossed "
                    f"(total ${new_total:.2f})")
        return res

    def reconcile(self, reservation_id: str, actual_usd: float,
                  actual_tokens: int = 0) -> None:
        self.store.execute(
            "UPDATE budget_reservations SET status='reconciled', "
            "actual_usd=?, tokens=tokens+? WHERE id=?",
            (round(max(actual_usd, 0.0), 6), int(actual_tokens),
             reservation_id))

    def release(self, reservation_id: str) -> None:
        self.store.execute(
            "UPDATE budget_reservations SET status='released' WHERE id=?",
            (reservation_id,))

    def snapshot(self, goal: dict) -> dict:
        soft, hard = self.goal_limits(goal)
        spent = self.goal_spent_usd(goal["id"])
        return {
            "goal_id": goal["id"],
            "soft_limit_usd": soft, "hard_ceiling_usd": hard,
            "spent_usd": round(spent, 4),
            "tokens_used": self.goal_tokens(goal["id"]),
            "daily_spend_usd": round(self.today_spend_usd(), 4),
            "daily_cap_usd": self.settings.max_cost_per_day_usd,
            "soft_crossed": spent >= soft,
        }
