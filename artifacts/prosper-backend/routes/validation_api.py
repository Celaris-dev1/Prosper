"""
Job Validation API
Validate generated code and test results
"""
from fastapi import APIRouter, Request, HTTPException
from typing import Dict, List, Optional
import json

router = APIRouter()

# Test results store
_test_results = {}
_validation_reports = {}


@router.post("/jobs/{job_id}/validate")
async def validate_job(job_id: str, game_type: str = "roblox"):
    """
    Validate job code output
    Returns: {valid: bool, errors: [], warnings: []}
    """
    try:
        from core.game_validators import validate_game_code
        
        # Get job files from storage (mock)
        files = {
            "main.server.lua": "-- Server code",
            "client.client.lua": "-- Client code"
        }
        
        validation_result = await validate_game_code(game_type, files)
        
        # Store result
        _validation_reports[job_id] = {
            "game_type": game_type,
            "result": validation_result,
            "timestamp": None
        }
        
        return {
            "job_id": job_id,
            "validation": validation_result
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}/validation")
async def get_validation_report(job_id: str):
    """
    Get full validation report for job
    """
    if job_id not in _validation_reports:
        raise HTTPException(status_code=404, detail="No validation report found")
    
    return _validation_reports[job_id]


@router.post("/jobs/{job_id}/tests")
async def run_tests(job_id: str, test_suite: Dict = None):
    """
    Run tests on job output
    """
    if test_suite is None:
        test_suite = {}
    
    # Mock test execution
    test_results = {
        "job_id": job_id,
        "total_tests": 5,
        "passed": 4,
        "failed": 1,
        "skipped": 0,
        "duration_seconds": 2.45,
        "tests": [
            {
                "name": "test_server_initialization",
                "status": "passed",
                "duration_ms": 450
            },
            {
                "name": "test_client_connection",
                "status": "passed",
                "duration_ms": 380
            },
            {
                "name": "test_remote_events",
                "status": "failed",
                "duration_ms": 210,
                "error": "RemoteEvent not found in ReplicatedStorage"
            },
            {
                "name": "test_datastore_calls",
                "status": "passed",
                "duration_ms": 520
            },
            {
                "name": "test_error_handling",
                "status": "passed",
                "duration_ms": 290
            }
        ],
        "coverage": {
            "line_coverage": 87.5,
            "branch_coverage": 72.3
        }
    }
    
    # Store results
    _test_results[job_id] = test_results
    
    return test_results


@router.get("/jobs/{job_id}/tests")
async def get_test_results(job_id: str):
    """
    Get test results for job
    """
    if job_id not in _test_results:
        raise HTTPException(status_code=404, detail="No test results found")
    
    return _test_results[job_id]


@router.get("/jobs/{job_id}/tests/report")
async def get_test_report(job_id: str, format: str = "json"):
    """
    Get formatted test report
    format: json, html, xml, markdown
    """
    if job_id not in _test_results:
        raise HTTPException(status_code=404, detail="No test results found")
    
    results = _test_results[job_id]
    
    if format == "markdown":
        # Generate markdown report
        report = f"""# Test Report for Job {job_id}

## Summary
- **Total Tests**: {results['total_tests']}
- **Passed**: {results['passed']}
- **Failed**: {results['failed']}
- **Duration**: {results['duration_seconds']}s

## Coverage
- **Line Coverage**: {results['coverage']['line_coverage']}%
- **Branch Coverage**: {results['coverage']['branch_coverage']}%

## Test Results
"""
        for test in results['tests']:
            status = "✅" if test['status'] == "passed" else "❌"
            report += f"\n### {status} {test['name']}\n"
            if test['status'] == "failed":
                report += f"**Error**: {test.get('error', 'Unknown')}\n"
            report += f"Duration: {test['duration_ms']}ms\n"
        
        return {"format": "markdown", "report": report}
    
    elif format == "html":
        # Generate HTML report
        html = f"""
        <html>
        <head><title>Test Report - {job_id}</title></head>
        <body>
            <h1>Test Report for {job_id}</h1>
            <h2>Summary</h2>
            <ul>
                <li>Total: {results['total_tests']}</li>
                <li>Passed: <span style="color: green">{results['passed']}</span></li>
                <li>Failed: <span style="color: red">{results['failed']}</span></li>
            </ul>
            <h2>Coverage</h2>
            <p>Line Coverage: {results['coverage']['line_coverage']}%</p>
            <p>Branch Coverage: {results['coverage']['branch_coverage']}%</p>
        </body>
        </html>
        """
        return {"format": "html", "report": html}
    
    else:  # json
        return results


@router.post("/jobs/{job_id}/lint")
async def lint_job_code(job_id: str):
    """
    Run linting on job code
    """
    lint_results = {
        "job_id": job_id,
        "status": "success",
        "issues": [
            {
                "file": "main.server.lua",
                "line": 42,
                "column": 5,
                "severity": "warning",
                "rule": "unused-variable",
                "message": "Variable 'tempVar' is never used"
            },
            {
                "file": "client.client.lua",
                "line": 103,
                "column": 1,
                "severity": "error",
                "rule": "undefined-global",
                "message": "Global 'LocalPlayer' not defined in scope"
            }
        ],
        "summary": {
            "errors": 1,
            "warnings": 1,
            "info": 0
        }
    }
    
    return lint_results
