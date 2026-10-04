"""Quick fix for a play-gate crash: stack frame -> source file -> one-file patch (conductor/quickfix.py)."""
import asyncio

from conductor import patcher, quickfix


def _project(tmp_path):
    w = tmp_path / "waves" / "src" / "WaveDirector.ts"
    w.parent.mkdir(parents=True)
    w.write_text("export class WaveDirector {\n  spawn() {\n    return SPAWN_RING_MAX * 2;\n  }\n}\n" * 3, encoding="utf-8")
    c = tmp_path / "config" / "constants.ts"
    c.parent.mkdir(parents=True)
    c.write_text("export const SPAWN_RING_MAX = 480;\n", encoding="utf-8")
    bundle = ["// ../../../tmp/tmpab12/config/constants.ts", "var SPAWN_RING_MAX = 480;",
              "// ../../../tmp/tmpab12/waves/src/WaveDirector.ts", "class WaveDirector {", "  spawn() {", "    return SPAWN_RING_MAX * 2;", "  }", "}"]
    (tmp_path / "main.js").write_text("\n".join(bundle), encoding="utf-8")
    return tmp_path, w


ERR = "[game] system update failed waveDirector ReferenceError: SPAWN_RING_MAX is not defined\n    at WaveDirector.spawn (http://127.0.0.1:1/main.js:6:12)"


def test_a_stack_frame_maps_to_its_source_file(tmp_path):
    proj, w = _project(tmp_path)
    hit = quickfix.locate(proj, [ERR])
    assert hit and hit[0]["unit"] == "waves" and hit[0]["file"] == "src/WaveDirector.ts"
    assert "SPAWN_RING_MAX is not defined" in hit[0]["error"]


def test_without_a_frame_a_missing_name_finds_the_files_that_use_it(tmp_path):
    proj, w = _project(tmp_path)
    (proj / "main.js").write_text("", encoding="utf-8")
    hit = quickfix.locate(proj, ["PAGEERROR ReferenceError: SPAWN_RING_MAX is not defined"])
    assert hit and hit[0]["file"] == "src/WaveDirector.ts"          # the definer (config) is not blamed


def test_facts_say_where_the_missing_name_lives(tmp_path):
    proj, w = _project(tmp_path)
    hit = quickfix.locate(proj, [ERR])[0]
    prob, facts = quickfix.problems_and_facts(proj, hit)
    assert prob[0].startswith("src/WaveDirector.ts:")
    assert "exported by config/constants.ts" in facts and "../../config/constants" in facts


def test_quick_fix_patches_the_file_and_can_restore_it(tmp_path):
    proj, w = _project(tmp_path)
    old = w.read_text()
    seen = []

    async def llm(prompt, system=None, mode=None):
        seen.append(prompt)
        return "```ts\nimport { SPAWN_RING_MAX } from '../../config/constants';\n" + old + "```"

    done = asyncio.run(quickfix.quick_fix(proj, [ERR], llm, patcher.patch_files))
    assert [d["file"] for d in done] == ["src/WaveDirector.ts"]
    assert "import { SPAWN_RING_MAX }" in w.read_text()
    assert "../../config/constants" in seen[0]                       # the facts reached the model
    quickfix.restore(proj, done)
    assert w.read_text() == old


def test_errors_that_are_not_the_games_are_ignored(tmp_path):
    proj, w = _project(tmp_path)
    assert quickfix.locate(proj, ["Failed to load resource: 404", "console.error something"]) == []
