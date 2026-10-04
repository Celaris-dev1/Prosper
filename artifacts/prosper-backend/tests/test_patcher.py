"""Targeted repair and provider slots (conductor/patcher.py, core/llm.py)."""
import asyncio
import json

from conductor import patcher
from core import llm


def run(c):
    return asyncio.run(c)


def _project(tmp_path):
    f = tmp_path / "integration_pass" / "src" / "integration" / "main.ts"
    f.parent.mkdir(parents=True)
    f.write_text("import { Hud } from '../nope/Hud';\n" + "export function start() {\n  const h = new Hud();\n  h.show();\n}\n" * 3, encoding="utf-8")
    return tmp_path, f


def test_patch_rewrites_only_the_blamed_file(tmp_path):
    proj, f = _project(tmp_path)
    other = proj / "hud" / "Hud.ts"; other.parent.mkdir(); other.write_text("export class Hud {}\n")
    old = f.read_text()
    seen = []

    async def fake(prompt, system=None, mode=None):
        seen.append(prompt)
        return "```ts\n" + old.replace("../nope/Hud", "../../../hud/Hud") + "```"

    done = run(patcher.patch_files(proj, "integration_pass", ["src/integration/main.ts: import '../nope/Hud' resolves to no file"], fake))
    assert done == ["src/integration/main.ts"]
    assert "../../../hud/Hud" in f.read_text()
    assert len(seen) == 1 and "CURRENT FILE" in seen[0]
    assert other.read_text() == "export class Hud {}\n"


def test_patch_refuses_a_shrunk_or_truncated_reply(tmp_path):
    proj, f = _project(tmp_path)
    old = f.read_text()
    for bad in ("```ts\nexport const x = 1;\n```", "```ts\n" + old[: len(old) // 2 + 30] + "\n```", ""):
        async def fake(prompt, system=None, mode=None, bad=bad):
            return bad
        assert run(patcher.patch_files(proj, "integration_pass", ["src/integration/main.ts:3 TS2339 nope"], fake)) == []
        assert f.read_text() == old


def test_patch_skips_files_it_cannot_name_or_that_are_huge(tmp_path):
    proj, f = _project(tmp_path)
    called = []

    async def fake(prompt, system=None, mode=None):
        called.append(1)
        return ""

    assert run(patcher.patch_files(proj, "integration_pass", ["UNWIRED_INTEGRATION: never imports units"], fake)) == []
    f.write_text("x" * (patcher.MAX_FILE_CHARS + 1))
    assert run(patcher.patch_files(proj, "integration_pass", ["src/integration/main.ts:1 TS1 e"], fake)) == []
    assert not called


def test_continue_truncated_joins_a_cut_off_line_and_a_clean_cut():
    body = "export function a() {\n  return 1;\n}\nexport function b() {\n  const x = [1, 2, 3"
    async def fake(prompt, system=None, mode=None):
        return "4];\n  return x;\n}"
    done = run(patcher.continue_truncated(body, "a.ts", fake))
    assert done and "[1, 2, 34];" in done and done.rstrip().endswith("}")

    body2 = "export function a() {\n  if (x) {\n    go();"
    async def fake2(prompt, system=None, mode=None):
        return "    go();\n  }\n}"          # repeats the last line: must not double it
    done2 = run(patcher.continue_truncated(body2, "a.ts", fake2))
    assert done2 and done2.count("go();") == 1


def test_continue_truncated_gives_up_when_still_unbalanced():
    async def fake(prompt, system=None, mode=None):
        return "foo(("
    assert run(patcher.continue_truncated("function a() {", "a.ts", fake)) is None


def test_provider_slots_prefer_the_free_provider(monkeypatch):
    monkeypatch.setattr(llm, "_SLOTS", {})
    monkeypatch.setenv("PROSPER_SLOTS_HCN", "1")
    attempts = [("hcn", "u", "kimi", ["k"]), ("nvidia", "u", "glm", ["k"])]

    async def go():
        assert [a[0] for a in llm._free_first(attempts)] == ["hcn", "nvidia"]
        await llm._slot("hcn").acquire()
        assert [a[0] for a in llm._free_first(attempts)] == ["nvidia", "hcn"]      # busy hcn drops behind
        llm._slot("hcn").release()
    run(go())


def test_slot_limits_are_configurable(monkeypatch):
    monkeypatch.setattr(llm, "_SLOTS", {})
    monkeypatch.setenv("PROSPER_SLOTS_NVIDIA", "0")
    assert llm._slot("nvidia") is None                       # 0 = unlimited
    assert llm._slot("someone_else") is None                 # unknown providers are not limited
    monkeypatch.setenv("PROSPER_SLOTS_NVIDIA", "2")
    assert llm._slot("nvidia")._value == 2


def test_usage_log_carries_the_unit(tmp_path, monkeypatch):
    log = tmp_path / "u.jsonl"
    monkeypatch.setenv("PROSPER_LLM_USAGE_LOG", str(log))
    tok = llm.CURRENT_UNIT.set("patch:integration_pass")
    try:
        llm._log_usage(ok=True)
    finally:
        llm.CURRENT_UNIT.reset(tok)
    assert json.loads(log.read_text())["unit"] == "patch:integration_pass"


def test_patch_refuses_a_reply_that_changes_almost_nothing(tmp_path):
    proj, f = _project(tmp_path)
    old = f.read_text()

    async def fake(prompt, system=None, mode=None):
        return "```ts\n" + old.rstrip("\n") + " \n```"          # one stray space, the problem is untouched

    assert run(patcher.patch_files(proj, "integration_pass", ["src/integration/main.ts:3 TS2339 nope"], fake)) == []
    assert f.read_text() == old
