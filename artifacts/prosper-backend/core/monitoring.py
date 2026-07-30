"""
Monitoring & Metrics System — Prosper 4.0
===========================================
Tracks platform health, performance, and cost metrics.

Provides:
  - Real-time platform status
  - LLM provider health monitoring
  - Job completion rates and latency
  - Cost breakdown by provider and project
  - Alerts for issues
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class MetricsSnapshot:
    """Point-in-time snapshot of platform metrics."""

    timestamp: datetime = field(default_factory=datetime.utcnow)

    # Job metrics
    total_jobs: int = 0
    completed_jobs: int = 0
    failed_jobs: int = 0
    avg_job_duration_seconds: float = 0.0

    # LLM provider metrics
    total_llm_calls: int = 0
    total_llm_cost_usd: float = 0.0
    avg_llm_latency_ms: float = 0.0

    # Quality metrics
    test_pass_rate: float = 0.0
    validation_pass_rate: float = 0.0

    # Queue metrics
    queue_depth: int = 0
    worker_count: int = 0

    # Error metrics
    critical_errors: int = 0
    warnings: int = 0


class MetricsCollector:
    """Collects and aggregates metrics from various sources."""

    def __init__(self):
        self.snapshots: List[MetricsSnapshot] = []
        self.max_snapshots = 1440  # Keep 24 hours of minute-level snapshots

    def record_snapshot(self, snapshot: MetricsSnapshot):
        """Record a metrics snapshot."""
        self.snapshots.append(snapshot)

        # Trim old snapshots
        if len(self.snapshots) > self.max_snapshots:
            self.snapshots = self.snapshots[-self.max_snapshots :]

    def get_current_snapshot(self) -> Optional[MetricsSnapshot]:
        """Get the most recent snapshot."""
        return self.snapshots[-1] if self.snapshots else None

    def get_snapshot_range(
        self, hours: int = 24
    ) -> List[MetricsSnapshot]:
        """Get snapshots from the last N hours."""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        return [s for s in self.snapshots if s.timestamp >= cutoff]

    def get_aggregated_metrics(self, hours: int = 24) -> Dict[str, Any]:
        """Get aggregated metrics for the last N hours."""
        snapshots = self.get_snapshot_range(hours)

        if not snapshots:
            return {}

        return {
            "period_hours": hours,
            "snapshots_count": len(snapshots),
            "job_metrics": {
                "total": sum(s.total_jobs for s in snapshots),
                "completed": sum(s.completed_jobs for s in snapshots),
                "failed": sum(s.failed_jobs for s in snapshots),
                "success_rate": (
                    sum(s.completed_jobs for s in snapshots)
                    / sum(s.total_jobs for s in snapshots)
                    if sum(s.total_jobs for s in snapshots) > 0
                    else 0
                ),
                "avg_duration_seconds": (
                    sum(s.avg_job_duration_seconds for s in snapshots) / len(snapshots)
                    if snapshots
                    else 0
                ),
            },
            "llm_metrics": {
                "total_calls": sum(s.total_llm_calls for s in snapshots),
                "total_cost_usd": sum(s.total_llm_cost_usd for s in snapshots),
                "avg_latency_ms": (
                    sum(s.avg_llm_latency_ms for s in snapshots) / len(snapshots)
                    if snapshots
                    else 0
                ),
            },
            "quality_metrics": {
                "avg_test_pass_rate": (
                    sum(s.test_pass_rate for s in snapshots) / len(snapshots)
                    if snapshots
                    else 0
                ),
                "avg_validation_pass_rate": (
                    sum(s.validation_pass_rate for s in snapshots) / len(snapshots)
                    if snapshots
                    else 0
                ),
            },
            "reliability": {
                "critical_errors": sum(s.critical_errors for s in snapshots),
                "warnings": sum(s.warnings for s in snapshots),
            },
        }


class HealthChecker:
    """Monitors platform health and detects issues."""

    def __init__(self):
        self.alerts: List[Dict[str, Any]] = []
        self.max_alerts = 100

    def check_health(self, metrics: MetricsSnapshot) -> List[Dict[str, Any]]:
        """Run health checks and return any alerts."""
        issues = []

        # High job failure rate
        if metrics.total_jobs > 0:
            failure_rate = metrics.failed_jobs / metrics.total_jobs
            if failure_rate > 0.1:  # > 10%
                issues.append({
                    "severity": "critical",
                    "title": "High Job Failure Rate",
                    "message": f"{failure_rate:.1%} of jobs failed",
                    "threshold": "< 10%",
                })

        # Long job duration
        if metrics.avg_job_duration_seconds > 300:  # > 5 minutes
            issues.append({
                "severity": "warning",
                "title": "Slow Job Processing",
                "message": f"Average job duration {metrics.avg_job_duration_seconds:.0f}s",
                "threshold": "< 300s",
            })

        # High LLM latency
        if metrics.avg_llm_latency_ms > 30000:  # > 30 seconds
            issues.append({
                "severity": "warning",
                "title": "High LLM Latency",
                "message": f"Average latency {metrics.avg_llm_latency_ms:.0f}ms",
                "threshold": "< 30000ms",
            })

        # High cost
        if metrics.total_llm_cost_usd > 100:
            issues.append({
                "severity": "info",
                "title": "High LLM Costs",
                "message": f"${metrics.total_llm_cost_usd:.2f} in LLM costs this period",
                "threshold": "< $100",
            })

        # Low test pass rate
        if metrics.test_pass_rate < 0.8 and metrics.test_pass_rate > 0:
            issues.append({
                "severity": "critical",
                "title": "Low Test Pass Rate",
                "message": f"{metrics.test_pass_rate:.1%} of tests passing",
                "threshold": "> 80%",
            })

        # Queue depth
        if metrics.queue_depth > 100:
            issues.append({
                "severity": "warning",
                "title": "Queue Backlog",
                "message": f"{metrics.queue_depth} jobs waiting in queue",
                "suggestion": "Consider scaling worker pool",
            })

        # Record alerts
        for issue in issues:
            self._add_alert(issue)

        return issues

    def _add_alert(self, alert: Dict[str, Any]):
        """Record an alert."""
        alert["timestamp"] = datetime.utcnow().isoformat()
        self.alerts.append(alert)

        # Trim old alerts
        if len(self.alerts) > self.max_alerts:
            self.alerts = self.alerts[-self.max_alerts :]

    def get_current_alerts(
        self, severity: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get current alerts, optionally filtered by severity."""
        if severity:
            return [a for a in self.alerts if a.get("severity") == severity]
        return self.alerts

    def get_alert_summary(self) -> Dict[str, int]:
        """Get count of alerts by severity."""
        summary = {"critical": 0, "warning": 0, "info": 0}
        for alert in self.alerts:
            severity = alert.get("severity", "info")
            if severity in summary:
                summary[severity] += 1
        return summary


class DashboardData:
    """Aggregates all dashboard data for frontend visualization."""

    def __init__(self, metrics: MetricsCollector, health: HealthChecker):
        self.metrics = metrics
        self.health = health

    def get_dashboard(self) -> Dict[str, Any]:
        """Get complete dashboard data."""
        current = self.metrics.get_current_snapshot()
        metrics_24h = self.metrics.get_aggregated_metrics(hours=24)
        metrics_7d = self.metrics.get_aggregated_metrics(hours=168)

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "current": current.to_dict() if current else {},
            "metrics_24h": metrics_24h,
            "metrics_7d": metrics_7d,
            "alerts": self.health.get_current_alerts(),
            "alert_summary": self.health.get_alert_summary(),
        }

    def get_status_page(self) -> Dict[str, Any]:
        """Get simple status page data."""
        current = self.metrics.get_current_snapshot()
        alerts = self.health.get_current_alerts("critical")

        status = "operational"
        if alerts:
            status = "degraded"

        return {
            "status": status,
            "last_updated": datetime.utcnow().isoformat(),
            "services": {
                "job_queue": "operational" if current and current.queue_depth < 100 else "degraded",
                "llm_providers": "operational" if current and current.total_llm_calls > 0 else "unknown",
                "database": "operational",
            },
            "incidents": alerts[:5],  # Last 5 critical issues
        }


# ── Global Instances ──────────────────────────────────────────────────────────

_global_collector: Optional[MetricsCollector] = None
_global_health_checker: Optional[HealthChecker] = None


def get_metrics_collector() -> MetricsCollector:
    """Get or create the global metrics collector."""
    global _global_collector
    if _global_collector is None:
        _global_collector = MetricsCollector()
    return _global_collector


def get_health_checker() -> HealthChecker:
    """Get or create the global health checker."""
    global _global_health_checker
    if _global_health_checker is None:
        _global_health_checker = HealthChecker()
    return _global_health_checker


def get_dashboard() -> DashboardData:
    """Get dashboard data aggregator."""
    return DashboardData(
        get_metrics_collector(),
        get_health_checker(),
    )
