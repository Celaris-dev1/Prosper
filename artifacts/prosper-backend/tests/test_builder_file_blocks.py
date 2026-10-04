"""The builder's === FILE === parser: stray markdown fences must never end up inside a generated file (df18d320 failed its integration bundle on this)."""
from conductor.builder import _extract_file_blocks


def body_of(text, path):
    return next(b["body"] for b in _extract_file_blocks(text) if b["path"] == path)


def test_unfenced_body_is_kept_as_is():
    t = "=== FILE: a.ts ===\nexport const a = 1;\n=== END FILE ===\n"
    assert body_of(t, "a.ts") == "export const a = 1;"


def test_fenced_body_is_unwrapped():
    t = "=== FILE: a.ts ===\n```ts\nexport const a = 1;\n```\n=== END FILE ===\n"
    assert body_of(t, "a.ts") == "export const a = 1;"


def test_closing_fence_without_an_opening_one_is_dropped():
    t = "=== FILE: s.ts ===\n// scene\nexport class S {}\n\nexport default S;\n```\n=== END FILE ===\n"
    assert body_of(t, "s.ts").endswith("export default S;") and "```" not in body_of(t, "s.ts")


def test_several_trailing_fences_and_the_next_file_are_handled():
    t = "=== FILE: a.ts ===\nlet a = 1;\n```\n```\n=== END FILE ===\n=== FILE: b.ts ===\nlet b = 2;\n```\n"
    assert body_of(t, "a.ts") == "let a = 1;" and body_of(t, "b.ts") == "let b = 2;"


def test_a_template_literal_inside_the_file_survives():
    t = "=== FILE: a.ts ===\nconst s = `x`;\nconsole.log(s);\n=== END FILE ===\n"
    assert "`x`" in body_of(t, "a.ts")
