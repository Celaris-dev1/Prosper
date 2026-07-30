"""
Commandment 7 — /analyze (ANALYZE)
Research Mode: Pandas/NumPy data analysis + LLM synthesis.
"""
import asyncio
import json
import os
import subprocess
import tempfile
import uuid

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional

from core.llm import llm_call

router = APIRouter()

ANALYZE_SYSTEM = """You are Prosper's Data Analyst. You receive raw data or analysis results
and produce a sharp, structured intelligence report.

Output Markdown:

## ANALYSIS REPORT
**Dataset:** {dataset}
**Method:** {method}

## KEY STATISTICS
[Table or bullet list of key metrics]

## PATTERNS & TRENDS
- Pattern 1
- Pattern 2

## ANOMALIES
- Any outliers or unexpected findings

## INTELLIGENCE INSIGHTS
- Insight 1 - [what it means]
- Insight 2 - [what it means]

## RECOMMENDED ACTIONS
1. Action 1
2. Action 2"""


class AnalyzeRequest(BaseModel):
    data: Optional[str] = None
    filepath: Optional[str] = None
    analysis_type: Optional[str] = "general"
    question: Optional[str] = None


@router.post("", summary="Deep data analysis with Pandas/NumPy + LLM synthesis")
async def analyze(req: AnalyzeRequest, request: Request):
    sensory = request.app.state.sensory
    task_id = str(uuid.uuid4())[:8]

    if not req.data and not req.filepath:
        raise HTTPException(400, "Provide either 'data' (raw text/JSON) or 'filepath' (server path)")

    raw_data = req.data
    stats_result: dict = {}

    if req.filepath:
        if not os.path.exists(req.filepath):
            raise HTTPException(404, f"File not found: {req.filepath}")
        stats_result = await asyncio.to_thread(_run_pandas_analysis, req.filepath, req.analysis_type)
        raw_data = json.dumps(stats_result, indent=2)
    elif req.data:
        try:
            parsed = json.loads(req.data)
            if isinstance(parsed, list) and len(parsed) > 0:
                stats_result = _analyze_json_list(parsed)
                raw_data = json.dumps(stats_result, indent=2)
        except json.JSONDecodeError:
            pass

    question_block = f"\n\n**Specific Question to Answer:** {req.question}" if req.question else ""
    prompt = f"""**Analysis Type:** {req.analysis_type}
**Dataset/Source:** {req.filepath or 'inline data'}
{question_block}

**Raw Data / Statistics:**
```
{(raw_data or '')[:6000]}
```

Generate the Analysis Report now."""

    report = await llm_call(
        prompt,
        system=ANALYZE_SYSTEM,
        mode="research",
        context=sensory.get_conversation(5),
    )

    sensory.append_message("user", f"/analyze: {req.analysis_type} analysis")
    sensory.append_message("assistant", report[:500] + "...")

    return {
        "task_id": task_id,
        "analysis_type": req.analysis_type,
        "statistics": stats_result,
        "report": report,
        "status": "ANALYSIS_COMPLETE",
        "next_action": "Call /archive to store this analysis as a Knowledge Crystal",
    }


def _run_pandas_analysis(filepath: str, analysis_type: str) -> dict:
    """Run pandas in a subprocess. Filepath is JSON-injected so a hostile path
    cannot break out of the script literal."""
    safe_path = json.dumps(filepath)
    script = f"""
import json, sys
import pandas as pd

path = {safe_path}
try:
    if path.endswith('.csv'):
        df = pd.read_csv(path)
    elif path.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(path)
    elif path.endswith('.json'):
        df = pd.read_json(path)
    else:
        print(json.dumps({{"error": "Unsupported file type"}}))
        sys.exit(1)

    result = {{
        "shape": list(df.shape),
        "columns": list(df.columns),
        "dtypes": {{k: str(v) for k, v in df.dtypes.items()}},
        "describe": json.loads(df.describe(include='all').fillna('').to_json()),
        "null_counts": df.isnull().sum().to_dict(),
        "sample": json.loads(df.head(5).fillna('').to_json(orient='records')),
    }}
    print(json.dumps(result))
except Exception as e:
    print(json.dumps({{"error": str(e)}}))
"""
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w") as f:
        f.write(script)
        tmp = f.name
    try:
        result = subprocess.run(["python3", tmp], capture_output=True, text=True, timeout=30)
        if result.stdout:
            try:
                return json.loads(result.stdout)
            except json.JSONDecodeError:
                return {"error": "Invalid JSON from pandas subprocess", "raw": result.stdout[:500]}
        return {"error": result.stderr or "no output"}
    except Exception as e:
        return {"error": str(e)}
    finally:
        try:
            os.unlink(tmp)
        except Exception:
            pass


def _analyze_json_list(data: list) -> dict:
    if not data or not isinstance(data[0], dict):
        return {"count": len(data), "type": "array"}
    keys = list(data[0].keys())
    numeric_stats = {}
    for key in keys:
        vals = [row.get(key) for row in data if isinstance(row.get(key), (int, float))]
        if vals:
            numeric_stats[key] = {
                "min": min(vals), "max": max(vals),
                "avg": round(sum(vals) / len(vals), 4),
                "count": len(vals),
            }
    return {
        "count": len(data),
        "columns": keys,
        "numeric_stats": numeric_stats,
        "sample": data[:3],
    }
