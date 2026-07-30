"""
Prosper Learning Engine - True Self-Learning System

Enables PROSPER to:
- Run experiments and learn from results
- Execute code and analyze outcomes
- Update knowledge based on feedback
- Self-improve from errors and successes
"""
import asyncio
import json
import os
import re
import subprocess
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from core.llm import llm_call
from memory.layer2 import WorkingMemory


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ExperimentStatus(Enum):
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    ANALYZING = "analyzing"
    LEARNED = "learned"


@dataclass
class Experiment:
    id: str
    hypothesis: str
    method: str
    code: str
    status: ExperimentStatus = ExperimentStatus.RUNNING
    created_at: str = field(default_factory=_utcnow_iso)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    result: Optional[Dict] = None
    error: Optional[str] = None
    learnings: List[str] = field(default_factory=list)
    iterations: int = 0
    max_iterations: int = 5


class LearningEngine:
    """Runs experiments, analyses results, and updates knowledge based on feedback."""

    def __init__(self, working_memory: WorkingMemory):
        self.working = working_memory
        self._experiments: Dict[str, Experiment] = {}
        self._knowledge_updates: List[Dict] = []

    async def run_experiment(
        self,
        hypothesis: str,
        method: str,
        code: str,
        max_iterations: int = 5,
    ) -> str:
        exp_id = f"exp_{uuid.uuid4().hex[:12]}"
        experiment = Experiment(
            id=exp_id,
            hypothesis=hypothesis,
            method=method,
            code=code,
            max_iterations=max_iterations,
        )
        self._experiments[exp_id] = experiment
        asyncio.create_task(self._execute_experiment(exp_id))
        return exp_id

    async def _execute_experiment(self, exp_id: str) -> None:
        experiment = self._experiments.get(exp_id)
        if not experiment:
            return

        experiment.started_at = _utcnow_iso()

        while experiment.iterations < experiment.max_iterations:
            experiment.iterations += 1
            try:
                result = await self._run_code_experiment(experiment.code)
                experiment.result = result

                analysis = await self._analyze_result(
                    experiment.hypothesis,
                    result,
                    experiment.iterations,
                )

                if analysis.get("success"):
                    experiment.status = ExperimentStatus.SUCCESS
                    experiment.learnings.append(analysis.get("learnings", ""))
                    break
                else:
                    experiment.code = await self._improve_code(
                        experiment.code,
                        result,
                        analysis.get("feedback", ""),
                    )
                    experiment.status = ExperimentStatus.RUNNING
            except Exception as e:
                experiment.error = str(e)
                experiment.status = ExperimentStatus.FAILED
                correction = await self._learn_from_error(experiment.hypothesis, str(e))
                experiment.code = correction
                experiment.status = ExperimentStatus.RUNNING

        if experiment.status in [ExperimentStatus.SUCCESS, ExperimentStatus.FAILED]:
            await self._finalize_experiment(experiment)

        await self._save_experiment(experiment)

    async def _run_code_experiment(self, code: str) -> Dict:
        """Execute code in a subprocess in a worker thread."""
        def _exec() -> Dict:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
                f.write(code)
                tmp = f.name
            try:
                result = subprocess.run(
                    ["python3", tmp],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                return {
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "returncode": result.returncode,
                    "success": result.returncode == 0,
                }
            except subprocess.TimeoutExpired:
                return {"error": "Execution timed out (60s)", "success": False}
            except Exception as e:
                return {"error": str(e), "success": False}
            finally:
                try:
                    os.unlink(tmp)
                except Exception:
                    pass

        return await asyncio.to_thread(_exec)

    async def _analyze_result(self, hypothesis: str, result: Dict, iteration: int) -> Dict:
        prompt = f"""Analyze this experiment to determine if the hypothesis is proven.

HYPOTHESIS: {hypothesis}
ITERATION: {iteration}

RESULT:
- Success: {result.get('success')}
- Output: {result.get('stdout', '')[:500]}
- Error: {result.get('stderr', '')[:500]}

Determine:
1. Did the experiment succeed?
2. What did we learn?
3. What feedback would improve the next iteration?

Respond in JSON:
{{"success": bool, "learnings": "what we learned", "feedback": "how to improve"}}"""

        response = await llm_call(
            prompt,
            system="""You are Prosper's experiment analyzer.
Analyse results objectively and provide actionable feedback.""",
            mode="default",
        )

        try:
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except Exception:
            pass

        return {
            "success": bool(result.get("success")),
            "learnings": response[:200],
            "feedback": "",
        }

    async def _improve_code(self, code: str, result: Dict, feedback: str) -> str:
        prompt = f"""Improve this code based on the feedback.

ORIGINAL CODE:
```{code}```

RESULT:
- Output: {result.get('stdout', '')[:300]}
- Error: {result.get('stderr', '')[:300]}

FEEDBACK: {feedback}

Respond with improved code only. No explanations."""

        improved = await llm_call(
            prompt,
            system="You are a code improvement engine. Fix errors and optimise.",
            mode="code",
        )

        if "```" in improved:
            code_match = re.search(r"```(?:\w+)?\n(.*?)```", improved, re.DOTALL)
            if code_match:
                return code_match.group(1)
        return improved

    async def _learn_from_error(self, hypothesis: str, error: str) -> str:
        prompt = f"""Analyse this error and generate corrected code.

HYPOTHESIS: {hypothesis}

ERROR: {error}

Generate corrected code that addresses this error. Output only code."""

        corrected = await llm_call(
            prompt,
            system="You are a code debugging engine. Fix errors and explain briefly.",
            mode="code",
        )

        if "```" in corrected:
            code_match = re.search(r"```(?:\w+)?\n(.*?)```", corrected, re.DOTALL)
            if code_match:
                return code_match.group(1)
        return corrected

    async def _finalize_experiment(self, experiment: Experiment) -> None:
        experiment.status = ExperimentStatus.LEARNED
        experiment.completed_at = _utcnow_iso()

        knowledge_entry = {
            "experiment_id": experiment.id,
            "hypothesis": experiment.hypothesis,
            "result": experiment.status.value,
            "learnings": experiment.learnings,
            "timestamp": experiment.completed_at,
            "iterations": experiment.iterations,
        }

        await self.working.set(f"learning:{experiment.id}", knowledge_entry)
        self._knowledge_updates.append(knowledge_entry)

    async def _save_experiment(self, experiment: Experiment) -> None:
        await self.working.set(f"experiment:{experiment.id}", {
            "id": experiment.id,
            "hypothesis": experiment.hypothesis,
            "method": experiment.method,
            "status": experiment.status.value,
            "created_at": experiment.created_at,
            "started_at": experiment.started_at,
            "completed_at": experiment.completed_at,
            "result": experiment.result,
            "error": experiment.error,
            "learnings": experiment.learnings,
            "iterations": experiment.iterations,
        })

    async def get_experiment_status(self, exp_id: str) -> Optional[Dict]:
        exp = self._experiments.get(exp_id)
        if exp:
            return {
                "id": exp.id,
                "hypothesis": exp.hypothesis,
                "status": exp.status.value,
                "iterations": exp.iterations,
                "result": exp.result,
                "learnings": exp.learnings,
            }
        stored = await self.working.get(f"experiment:{exp_id}")
        if stored:
            return stored
        return None

    async def get_all_learnings(self) -> List[Dict]:
        learnings = []
        keys = await self.working.keys("learning:*")
        for key in keys:
            entry = await self.working.get(key)
            if entry:
                learnings.append(entry)
        return learnings

    async def learn_from_topic(self, topic: str, goal: str) -> str:
        return await self.run_experiment(
            hypothesis=f"Can we achieve: {goal} using {topic}?",
            method="Research + Code Execution + Analysis",
            code=f"# Research and learn about {topic}\n# Goal: {goal}\n\n# Your code here",
            max_iterations=5,
        )
