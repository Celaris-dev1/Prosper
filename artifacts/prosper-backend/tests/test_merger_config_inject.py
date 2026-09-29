"""Boot-config injections land in the Phaser game config, never in strings."""
import re
from core.game_system_merger import _in_game_config


def test_injection_skips_strings_and_earlier_objects():
    code = ('var TOPICS = {\n  SCENE_CHANGED: "scene:changed",\n};\nvar other = {\n  scene: null,\n};\n'
            'const config = {\n  type: Phaser.AUTO,\n  scale: { mode: 1 },\n  scene: [A],\n};\n')
    out = _in_game_config(code, lambda c: re.sub(
        r"(?m)^([ \t]*)((?:scale|input|physics|scene|callbacks|loader)\s*:)",
        "\\1render: { preserveDrawingBuffer: true },\n\\1\\2", c, count=1))
    assert '"scene:changed"' in out and "other = {\n  scene: null" in out
    assert "type: Phaser.AUTO,\n  render: { preserveDrawingBuffer: true },\n  scale:" in out
