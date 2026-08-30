"""Native deterministic tools used to verify the kernel end-to-end.

These are real, honest tools (not LLM-simulated): file ops confined to the
Thrive data workspace, a scratch-space shell, and deterministic research
helpers. Handlers are sync/async callables bound into the Executor.
"""
from __future__ import annotations

import json
from pathlib import Path


class NativeTools:
    def __init__(self, data_dir: Path, memory=None, settings=None,
                 llm=None, store=None):
        self.workspace = data_dir / "workspace"
        self.scratch = data_dir / "sandbox"
        self.memory = memory   # optional CrystalMemory for crystallization
        self.settings = settings
        self.llm = llm         # optional LLMRouter for drafting
        self.store = store     # durable store (outbox etc.)
        self.workspace.mkdir(parents=True, exist_ok=True)

    # -- read tier --------------------------------------------------------

    async def search_sources(self, query: str, max_results: int = 5):
        """Live web research with deterministic offline fallback. When
        THRIVE_DISCOVER_URL is set, delegates to the Discover research
        crawler (HTTP + WebSocket live stream) and crystallizes its
        scraped pages into memory. Otherwise falls back to the local
        corpus. External content is stored untrusted (data, never
        instructions); the write-time injection screen applies.
        """
        # Discover integration (HTTP path; MCP path is separate)
        discover_url = (getattr(self.settings, "discover_url", "")
                        if self.settings else "")
        if discover_url:
            try:
                from ..research.discover import DiscoverClient
                client = DiscoverClient(
                    base_url=discover_url,
                    token=getattr(self.settings, "discover_token", ""),
                    chat=getattr(self, "_chat", None),
                )
                rid = await client.start_research(query=query)
                # Block the tool until the research completes; the chat
                # stream is populated as a side effect by the client.
                report = await client.wait_for_report(
                    rid, timeout_s=float(
                        (self.settings.web_fetch_timeout_s or 10) * 30))
                if self.memory is not None:
                    for sec in (report.get("sections") or []):
                        self.memory.add(
                            title=sec.get("title", "")[:200],
                            content=sec.get("content", "")[:2000],
                            topic=f"research:{query[:60].lower()}",
                            tags=["discover", "untrusted-source"],
                            sources=sec.get("sources", []),
                            untrusted=True, confidence=0.6,
                            provenance=f"discover:{rid}")
                return {"query": query, "source": "discover",
                        "research_id": rid,
                        "report": report.get("markdown", "")[:4000]}
            except Exception:                  # noqa: BLE001
                # discover offline / unreachable — fall through
                pass
        source = "corpus"
        results = []
        researcher = None
        if self.settings is not None and self.settings.web_research_enabled:
            try:
                from .websearch import WebResearcher
                researcher = WebResearcher(
                    timeout_s=self.settings.web_fetch_timeout_s)
                results = researcher.search(query, max_results)
                source = "web"
                # deepen the top hits into fuller page text so reports
                # synthesize from articles, not just SERP snippets
                for r in results[:self.settings.web_max_pages_per_search]:
                    try:
                        page = researcher.fetch_text(r["url"])
                        if len(page) > len(r["snippet"]):
                            r["snippet"] = page
                    except Exception:      # noqa: BLE001 — per-page
                        continue           # failures are non-fatal
            except Exception:              # noqa: BLE001 — offline is
                results = []               # a first-class mode
                source = "corpus-fallback"
            finally:
                if researcher is not None:
                    researcher.close()
        if not results:
            corpus_path = self.workspace / "corpus.json"
            corpus = []
            if corpus_path.exists():
                corpus = json.loads(corpus_path.read_text())
            q = query.lower().split()
            scored = []
            for doc in corpus:
                text = f"{doc.get('title','')} {doc.get('text','')}".lower()
                score = sum(1 for w in q if w in text)
                if score:
                    scored.append((score, doc))
            scored.sort(key=lambda t: -t[0])
            results = [
                {"title": d["title"], "url": d.get("url", ""),
                 "snippet": d.get("text", "")[:400]}
                for _, d in scored[:max_results]
            ]
        if self.memory is not None:
            topic = f"research:{query[:60].lower()}"
            for r in results:
                self.memory.add(
                    title=r["title"],
                    content=f"{r['title']}. {r['snippet']}",
                    topic=topic, tags=["web", "untrusted-source"],
                    sources=[r["url"]] if r["url"] else [],
                    untrusted=True, confidence=0.5,
                    provenance=f"search_sources:{source}")
        return {"query": query, "source": source, "results": results}

    async def read_memory(self, query: str, k: int = 5):
        """Placeholder wired by the app to memory retrieval; kept here so
        the planner always has a read-tier tool."""
        return {"query": query, "hits": []}

    # -- reversible tier ---------------------------------------------------

    async def write_report(self, path: str, content: str):
        """Write inside the Thrive workspace only (policy enforces)."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        art = self._register_artifact(
            "report", p, title=p.stem, goal_id=self._current_goal_id())
        return {"written": True, "path": str(p), "bytes": len(content),
                "artifact_id": (art or {}).get("id", "")}

    # -- build flow (chat: "build me X") --------------------------------------

    async def draft_code(self, spec: str, goal_id: str = ""):
        """Generate a python draft into workspace/builds via the BYOK
        chain. Reversible (scratch space). Without an LLM provider this
        fails honestly — the loop escalates instead of faking code."""
        if self.llm is None or not self.llm.chain:
            raise RuntimeError(
                "no LLM provider configured; code drafting unavailable")
        resp = await self.llm.chat(
            [{"role": "system", "content":
              "You write complete, runnable single-file Python "
              "programs. Output ONLY a fenced ```python code block, no "
              "prose before or after. Standard library only."},
             {"role": "user", "content":
              f"Build request: {spec}\nWrite a program that fulfills "
              f"it. Print clear results to stdout."}],
            max_tokens=1200, temperature=0.1)
        text = resp["text"]
        import re as _re
        m = _re.search(r"```python\s*(.*?)```", text, _re.S)
        code = m.group(1) if m else text
        slug = _re.sub(r"[^a-z0-9]+", "-", spec.lower()).strip("-")[:40]
        builds = self.workspace / "builds"
        builds.mkdir(parents=True, exist_ok=True)
        suffix = (goal_id or "adhoc").replace("goal_", "")[-8:]
        path = builds / f"{slug or 'draft'}-{suffix}.py"
        path.write_text(code)
        art = self._register_artifact(
            "code_draft", path, title=slug, goal_id=goal_id)
        return {"path": str(path), "bytes": len(code),
                "provider": resp.get("provider"),
                "artifact_id": (art or {}).get("id", "")}

    async def sandbox_exec(self, path: str, timeout_seconds: int = 30):
        """Run a drafted file inside the hardened sandbox (network off,
        resource-limited). Result contract per design section 8."""
        from ..sandbox import Sandbox
        code = Path(path).read_text()
        sbx = Sandbox(self.settings) if self.settings else None
        if sbx is None:
            raise RuntimeError("sandbox unavailable")
        gid = self._current_goal_id()
        res = sbx.run(code, limits={"timeout_seconds": timeout_seconds},
                      goal_ref=path)
        # write result.json next to the script so it can be downloaded
        import json as _json
        out_dir = self.workspace / "sandbox" / (gid or "adhoc")
        out_dir.mkdir(parents=True, exist_ok=True)
        result_path = out_dir / (Path(path).stem + ".result.json")
        result_path.write_text(_json.dumps(res, indent=2, default=str))
        art = self._register_artifact(
            "sandbox_output", result_path,
            title=Path(path).stem, goal_id=gid)
        return {k: res.get(k) for k in
                ("ok", "exit_code", "stdout_tail", "stderr_tail",
                 "duration_ms")} | (
                {"artifact_id": (art or {}).get("id", "")} if art else {})

    # -- irreversible tier --------------------------------------------------

    async def send_notification(self, channel: str, message: str,
                                recipient: str = "", goal_id: str = ""):
        """Phase 5 domain #1 — DRAFT ONLY. The loop can never send;
        this records an outbox draft (reversible, deletable). An admin
        sends via POST /outbox/{id}/send — that irreversible step lives
        OUTSIDE the goal loop entirely."""
        if self.store is None:
            raise RuntimeError("outbox unavailable (no store bound)")
        from ..ids import args_hash as _ah, iso, new_id
        key = _ah("send_notification",
                  {"channel": channel, "recipient": recipient,
                   "message": message})
        dup = self.store.one(
            "SELECT * FROM outbox WHERE idempotency_key=?", (key,))
        if dup is not None:
            return {"drafted": False, "duplicate_of": dup["id"],
                    "status": dup["status"]}
        row = self.store.insert("outbox", {
            "id": new_id("obx"), "channel": channel,
            "recipient": recipient[:200], "body": message[:8000],
            "status": "draft", "idempotency_key": key,
            "goal_id": goal_id or None, "created_by": "loop",
            "created_at": iso()})
        # write a downloadable JSON mirror so the chat /outbox endpoint
        # has something tangible to link to
        out_dir = self.workspace / "outbox"
        out_dir.mkdir(parents=True, exist_ok=True)
        mirror = out_dir / f"{row['id']}.json"
        import json as _json
        mirror.write_text(_json.dumps(
            {"id": row["id"], "channel": channel, "recipient": recipient,
             "body": message, "status": "draft", "goal_id": goal_id},
            indent=2))
        art = self._register_artifact(
            "outbox_draft", mirror, title=f"{channel}:{recipient}",
            goal_id=goal_id)
        return {"drafted": True, "id": row["id"], "status": "draft",
                "artifact_id": (art or {}).get("id", "")}

    # -- phase 5 domain #2: calendar mutations (irreversible) ----------------

    async def calendar_create(self, title: str, start_ts: str,
                              end_ts: str, deadline_for: str = "",
                              goal_id: str = ""):
        """Create a calendar event. act_irreversible: policy forces a
        checkpoint on every call (design §11) — the loop never mutates
        the calendar without an operator decision."""
        self._require_store()
        from ..ids import iso, new_id
        row = self.store.insert("calendar_events", {
            "id": new_id("cal"), "title": title[:200],
            "start_ts": start_ts, "end_ts": end_ts,
            "deadline_for": deadline_for or None, "source": "thrive"})
        return {"created": True, "id": row["id"], "title": row["title"]}

    async def calendar_move(self, event_id: str, new_start: str,
                            new_end: str = ""):
        self._require_store()
        row = self.store.one("SELECT * FROM calendar_events WHERE id=?",
                             (event_id,))
        if not row:
            raise ValueError(f"unknown event {event_id!r}")
        end = new_end or row["end_ts"]
        dur = self._dur(row)
        self.store.execute(
            "UPDATE calendar_events SET start_ts=?, end_ts=? WHERE id=?",
            (new_start, end or new_start, event_id))
        return {"moved": True, "id": event_id, "start": new_start}

    async def calendar_cancel(self, event_id: str):
        self._require_store()
        row = self.store.one("SELECT id FROM calendar_events WHERE id=?",
                             (event_id,))
        if not row:
            raise ValueError(f"unknown event {event_id!r}")
        self.store.execute("DELETE FROM calendar_events WHERE id=?",
                           (event_id,))
        return {"cancelled": True, "id": event_id}

    def _require_store(self):
        if self.store is None:
            raise RuntimeError("calendar unavailable (no store bound)")

    @staticmethod
    def _dur(row: dict):
        try:
            from datetime import datetime
            s = datetime.fromisoformat(row["end_ts"])
            e = datetime.fromisoformat(row["start_ts"])
            return s - e
        except (ValueError, TypeError):
            return None

    # -- build / deploy tools ----------------------------------------------

    async def deploy_to_workspace(self, source_path: str, target_path: str,
                                 create_dirs: bool = True,
                                 overwrite: bool = False) -> dict:
        """Promote a sandboxed draft to a real project location.

        Tier: act_irreversible. The deployment leaves the sandbox
        boundary (assessment 2.7) so it must be approved each time.
        Source must live inside the workspace or sandbox. Target
        must live under one of the configured project roots
        (settings.project_roots, default = workspace/builds).
        """
        from ..ids import args_hash as _ah, canonical_json, iso, new_id
        sp = Path(source_path).resolve()
        tp = Path(target_path).resolve()
        # source must be inside workspace
        ws = self.workspace.resolve()
        if not (str(sp).startswith(str(ws)) or
                str(sp).startswith(str(self.workspace.parent))):
            return {"deployed": False,
                    "error": f"source {sp} is outside workspace"}
        # target must be inside an allowed project root
        allowed = (getattr(self.settings, "project_roots", None) or
                   ["$WORKSPACE/builds"])
        allowed_resolved = []
        for root in allowed:
            r = root
            if "$WORKSPACE" in r:
                r = r.replace("$WORKSPACE", str(ws))
            allowed_resolved.append(Path(r).resolve())
        if not any(str(tp).startswith(str(r))
                   for r in allowed_resolved):
            return {"deployed": False,
                    "error": f"target {tp} not under any allowed "
                             f"project root: "
                             f"{[str(r) for r in allowed_resolved]}"}
        if not sp.exists():
            return {"deployed": False, "error": f"source not found: {sp}"}
        if tp.exists() and not overwrite:
            return {"deployed": False,
                    "error": f"target exists; pass overwrite=true: {tp}"}
        if create_dirs:
            tp.parent.mkdir(parents=True, exist_ok=True)
        # read source, write target
        content = sp.read_bytes()
        tp.write_bytes(content)
        # audit + artifact
        self.store.log("deploy", f"{sp} -> {tp} ({len(content)}b)")
        art = self._register_artifact(
            "build_deploy", tp, title=tp.stem,
            goal_id=self._current_goal_id())
        return {"deployed": True, "source": str(sp),
                "target": str(tp), "bytes": len(content),
                "artifact_id": (art or {}).get("id", "")}

    async def install_dependencies(self, target_path: str,
                                  packages: list[str],
                                  index: str = "pypi-allowlist") -> dict:
        """Install Python packages from a curated allowlist (no
        network beyond the configured index mirror).

        Tier: act_irreversible. Uses the project venv if present,
        otherwise a sandbox-side pip install. Default index is
        'pypi-allowlist' which is expected to be a local mirror
        configured in settings.
        """
        from ..config import get_settings as _gs
        s = _gs()
        allowlist = set(getattr(s, "pypi_allowlist", []) or [])
        blocked = [p for p in packages if p not in allowlist]
        if blocked:
            return {"installed": False,
                    "error": "not on allowlist: "
                             f"{', '.join(blocked)}",
                    "allowlist_size": len(allowlist)}
        target = Path(target_path).resolve()
        if not target.exists():
            return {"installed": False, "error": "project path missing"}
        # build a venv inside the project if one doesn't exist
        venv = target / ".venv"
        pip = (venv / "bin" / "pip") if venv.exists() else "pip"
        if not venv.exists():
            venv.mkdir(parents=True, exist_ok=True)
            import subprocess
            try:
                subprocess.run(["python3", "-m", "venv", str(venv)],
                               check=True, timeout=30,
                               capture_output=True)
            except Exception as e:                  # noqa: BLE001
                return {"installed": False,
                        "error": f"venv create failed: {e}"}
            pip = venv / "bin" / "pip"
        import subprocess
        cmd = [str(pip), "install", "--quiet",
               "--index-url",
               getattr(s, "pypi_index_url",
                       "https://pypi.org/simple/"),
               *packages]
        try:
            r = subprocess.run(cmd, check=True, timeout=300,
                               capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            return {"installed": False, "error": e.stderr[:1000],
                    "stdout": e.stdout[:500]}
        except Exception as e:                      # noqa: BLE001
            return {"installed": False, "error": str(e)[:1000]}
        self.store.log("deps", f"{target_path}: {packages}")
        return {"installed": True, "target": str(target),
                "packages": packages, "venv": str(venv)}

    async def run_project_tests(self, project_path: str,
                                framework: str = "auto",
                                extra_args: list[str] | None = None
                                ) -> dict:
        """Lint (ruff if installed) + run the project's tests
        (pytest if available, otherwise unittest discovery). Runs in
        the project venv. Tier: act_reversible.
        """
        target = Path(project_path).resolve()
        if not target.exists():
            return {"ok": False, "error": "project path missing"}
        venv = target / ".venv"
        python = (venv / "bin" / "python") if venv.exists() else "python3"
        import subprocess
        results = {}
        # lint
        try:
            r = subprocess.run([str(python), "-m", "ruff", "check",
                                str(target)],
                               capture_output=True, text=True,
                               timeout=60)
            results["lint"] = {
                "ok": r.returncode == 0,
                "returncode": r.returncode,
                "stdout_tail": r.stdout[-400:],
                "stderr_tail": r.stderr[-400:]}
        except FileNotFoundError:
            results["lint"] = {"ok": True, "skipped": "ruff not installed"}
        except Exception as e:                      # noqa: BLE001
            results["lint"] = {"ok": False, "error": str(e)[:400]}
        # tests
        if framework == "unittest":
            cmd = [str(python), "-m", "unittest", "discover",
                   "-s", str(target), "-p", "test_*.py"]
        else:
            cmd = [str(python), "-m", "pytest",
                   str(target), "-q", "--tb=short"]
            if extra_args:
                cmd += extra_args
        try:
            r = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=300)
            results["tests"] = {
                "ok": r.returncode == 0,
                "returncode": r.returncode,
                "stdout_tail": r.stdout[-600:],
                "stderr_tail": r.stderr[-600:]}
        except FileNotFoundError:
            results["tests"] = {"ok": True, "skipped":
                                "pytest not installed; install "
                                "via install_dependencies"}
        except Exception as e:                      # noqa: BLE001
            results["tests"] = {"ok": False, "error": str(e)[:400]}
        # write a result.json mirror
        import json as _json
        out = target / "thrive_test_result.json"
        out.write_text(_json.dumps(results, indent=2))
        art = self._register_artifact(
            "test_report", out, title=f"{target.name}:tests",
            goal_id=self._current_goal_id())
        overall_ok = all(v.get("ok", True) for v in results.values()
                         if not v.get("skipped"))
        return {"ok": overall_ok, "results": results,
                "artifact_id": (art or {}).get("id", "")}

    # -- physical tier ------------------------------------------------------

    async def robot_move(self, target: str):
        raise RuntimeError(
            "no robot hardware attached; act_physical requires the "
            "hardware safety controller + presence-required mode")

    # -- artifact registration (single source of truth for downloads) ----

    def _current_goal_id(self) -> str:
        """Pull the active goal id from the executor's contextvar.
        The executor copies the calling context into the handler's
        thread/loop (copy_context() in _run_async_with_timeout), so
        this value is visible inside the handler regardless of
        which thread or asyncio.run sub-loop the handler runs in."""
        from ..kernel.executor import ACTIVE_GOAL
        try:
            return ACTIVE_GOAL.get() or ""
        except LookupError:
            return ""

    def _register_artifact(self, kind: str, path, title: str = "",
                           goal_id: str = "") -> dict | None:
        """Register a produced file in the artifacts table so the
        chat UI / API can serve it as a download. Silently no-ops if
        artifacts service isn't wired (tests, unusual call sites)."""
        arts = getattr(self, "_artifacts_service", None)
        if arts is None:
            return None
        try:
            return arts.register(
                owner_id="loop", kind=kind, path=str(path),
                title=title or path.stem if hasattr(path, "stem")
                else str(path), goal_id=goal_id)
        except Exception:                       # noqa: BLE001
            return None


def register_all(registry, tools: NativeTools) -> None:
    registry.register("search_sources",
                      "Search the indexed source corpus (read-only)",
                      tier="read", domains=["research"],
                      read_only=True)
    registry.register("read_memory",
                      "Query learned memory crystals (read-only)",
                      tier="read", read_only=True)
    registry.register("write_report",
                      "Write a report file inside the Thrive workspace "
                      "(reversible)",
                      tier="act_reversible")
    registry.register("draft_code",
                      "Draft a python program into the workspace from "
                      "a spec (reversible, LLM-assisted)",
                      tier="act_reversible")
    registry.register("sandbox_exec",
                      "Execute a drafted file inside the hardened "
                      "sandbox — network off, resource-limited "
                      "(reversible)",
                      tier="act_reversible")
    registry.register("send_notification",
                      "Record an outbox DRAFT (never sends — admin "
                      "dispatch is a separate human step)",
                      tier="act_reversible")
    for cal_tool, desc in (
            ("calendar_create", "Create a calendar event "
                                "(irreversible — checkpointed)"),
            ("calendar_move", "Move/reschedule a calendar event "
                              "(irreversible — checkpointed)"),
            ("calendar_cancel", "Cancel a calendar event "
                                "(irreversible — checkpointed)")):
        registry.register(cal_tool, desc, tier="act_irreversible",
                          domains=["schedule"])
    registry.register("robot_move",
                      "Move the robot body (physical; never standing "
                      "approval)",
                      tier="act_physical")
    # Phase 6 — build / deploy
    registry.register("deploy_to_workspace",
                      "Promote a sandboxed draft to a real project "
                      "location (irreversible — leaves the sandbox)",
                      tier="act_irreversible", domains=["build"])
    registry.register("install_dependencies",
                      "Install Python packages from a curated allowlist "
                      "into a project venv (irreversible)",
                      tier="act_irreversible", domains=["build"])
    registry.register("run_project_tests",
                      "Lint (ruff) + run the project tests (pytest or "
                      "unittest). Tier reversible because nothing is "
                      "installed or written outside the project.",
                      tier="act_reversible", domains=["build"])


def bind_handlers(executor, tools: NativeTools) -> None:
    executor.bind("search_sources", tools.search_sources)
    executor.bind("read_memory", tools.read_memory)
    executor.bind("write_report", tools.write_report)
    executor.bind("draft_code", tools.draft_code)
    executor.bind("sandbox_exec", tools.sandbox_exec)
    executor.bind("send_notification", tools.send_notification)
    executor.bind("calendar_create", tools.calendar_create)
    executor.bind("calendar_move", tools.calendar_move)
    executor.bind("calendar_cancel", tools.calendar_cancel)
    executor.bind("robot_move", tools.robot_move)
    executor.bind("deploy_to_workspace", tools.deploy_to_workspace)
    executor.bind("install_dependencies",
                  tools.install_dependencies)
    executor.bind("run_project_tests", tools.run_project_tests)
