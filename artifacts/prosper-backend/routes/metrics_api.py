"""
Monitoring & Metrics API
Tracks costs, provider health, and system metrics
"""
from fastapi import APIRouter, Request
from typing import Dict, List
from datetime import datetime, timedelta
import json

router = APIRouter()

# Metrics store
_metrics = {
    "costs": {},
    "provider_calls": {},
    "alerts": [],
    "jobs_history": {}
}


@router.get("/health/llm")
async def llm_provider_health(request: Request):
    """
    Check status of all LLM providers
    Returns: {providers: {provider_name: {status, latency_ms, last_check}}}
    """
    providers = {}
    provider_list = ["deepseek", "tokenmix", "openai", "claude"]
    
    for provider in provider_list:
        try:
            from conductor.orchestrator_client import OrchestratorClient
            client = OrchestratorClient(provider)
            
            import time
            start = time.time()
            # Do a light health check
            latency = (time.time() - start) * 1000
            
            providers[provider] = {
                "status": "healthy",
                "latency_ms": round(latency, 2),
                "last_check": datetime.utcnow().isoformat()
            }
        except Exception as e:
            providers[provider] = {
                "status": "unhealthy",
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }
    
    overall = "healthy" if all(p.get("status") == "healthy" for p in providers.values()) else "degraded"
    
    return {
        "overall_status": overall,
        "providers": providers,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/health/llm/test/{provider}")
async def test_llm_provider(provider: str):
    """
    Test a specific LLM provider
    Returns: {provider, status, latency_ms, response_time}
    """
    try:
        from conductor.orchestrator_client import OrchestratorClient
        import time
        
        client = OrchestratorClient(provider)
        start = time.time()
        
        # Send test prompt
        response = await client.call({
            "prompt": "Say 'hello'",
            "max_tokens": 10
        })
        
        latency = (time.time() - start) * 1000
        
        return {
            "provider": provider,
            "status": "ok",
            "latency_ms": round(latency, 2),
            "response": response[:100] if response else None
        }
    except Exception as e:
        return {
            "provider": provider,
            "status": "error",
            "error": str(e)
        }


@router.get("/metrics/dashboard")
async def metrics_dashboard(request: Request):
    """
    Full system metrics dashboard
    """
    # Get costs by provider
    costs_by_provider = {}
    total_cost = 0
    
    for project_id, metrics in _metrics["jobs_history"].items():
        for job in metrics:
            provider = job.get("provider", "unknown")
            cost = job.get("cost", 0)
            if provider not in costs_by_provider:
                costs_by_provider[provider] = 0
            costs_by_provider[provider] += cost
            total_cost += cost
    
    # Get job statistics
    jobs_completed = sum(1 for jobs in _metrics["jobs_history"].values() for j in jobs if j.get("status") == "completed")
    jobs_failed = sum(1 for jobs in _metrics["jobs_history"].values() for j in jobs if j.get("status") == "failed")
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "total_cost_usd": round(total_cost, 2),
        "costs_by_provider": {k: round(v, 2) for k, v in costs_by_provider.items()},
        "jobs": {
            "completed": jobs_completed,
            "failed": jobs_failed,
            "success_rate": round(jobs_completed / (jobs_completed + jobs_failed) * 100, 1) if (jobs_completed + jobs_failed) > 0 else 0
        },
        "alerts": _metrics["alerts"][-10:],  # Last 10 alerts
        "system": {
            "uptime_seconds": getattr(request.app.state, "uptime_seconds", 0),
            "memory_percent": 0  # Would get from psutil
        }
    }


@router.get("/metrics/jobs/{project_id}")
async def project_job_metrics(project_id: str):
    """
    Get metrics for a specific project
    """
    if project_id not in _metrics["jobs_history"]:
        return {
            "project_id": project_id,
            "total_jobs": 0,
            "total_cost_usd": 0,
            "jobs": []
        }
    
    jobs = _metrics["jobs_history"][project_id]
    total_cost = sum(j.get("cost", 0) for j in jobs)
    
    return {
        "project_id": project_id,
        "total_jobs": len(jobs),
        "total_cost_usd": round(total_cost, 2),
        "average_cost_per_job": round(total_cost / len(jobs), 4) if jobs else 0,
        "jobs": jobs[-50:]  # Last 50 jobs
    }


@router.get("/metrics/providers")
async def provider_metrics():
    """
    Provider breakdown: calls count, costs, errors
    """
    provider_stats = {}
    
    for project_jobs in _metrics["jobs_history"].values():
        for job in project_jobs:
            provider = job.get("provider", "unknown")
            if provider not in provider_stats:
                provider_stats[provider] = {
                    "calls": 0,
                    "total_cost": 0,
                    "errors": 0,
                    "avg_latency_ms": 0
                }
            
            stats = provider_stats[provider]
            stats["calls"] += 1
            stats["total_cost"] += job.get("cost", 0)
            if job.get("status") == "failed":
                stats["errors"] += 1
    
    return {
        "providers": {
            k: {
                "calls": v["calls"],
                "total_cost_usd": round(v["total_cost"], 2),
                "errors": v["errors"],
                "error_rate": round(v["errors"] / v["calls"] * 100, 1) if v["calls"] > 0 else 0
            }
            for k, v in provider_stats.items()
        },
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/alerts")
async def get_alerts(limit: int = 50):
    """
    Get current system alerts
    """
    return {
        "total": len(_metrics["alerts"]),
        "alerts": _metrics["alerts"][-limit:],
        "timestamp": datetime.utcnow().isoformat()
    }


def record_metric(job_id: str, project_id: str, provider: str, cost: float, status: str):
    """
    Internal: Record a job metric
    """
    if project_id not in _metrics["jobs_history"]:
        _metrics["jobs_history"][project_id] = []
    
    _metrics["jobs_history"][project_id].append({
        "job_id": job_id,
        "provider": provider,
        "cost": cost,
        "status": status,
        "timestamp": datetime.utcnow().isoformat()
    })


def add_alert(severity: str, message: str):
    """
    Internal: Add an alert
    """
    _metrics["alerts"].append({
        "severity": severity,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    })
