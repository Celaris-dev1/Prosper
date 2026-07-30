"""
core/gdscript_linter.py — Prosper GDScript Linter
Regex-based static analysis covering Godot-3→4 migrations, safety patterns,
performance anti-patterns, and style issues. Runs before every patch round
so the LLM gets clean inputs rather than fixing the same issues repeatedly.
"""
from __future__ import annotations
import re
from dataclasses import dataclass,field
from typing import Any,Dict,List

@dataclass
class LintIssue:
    rule:str; severity:str; line:int; col:int; message:str; fix:str=""
    def to_dict(self): return {"rule":self.rule,"severity":self.severity,"line":self.line,
        "col":self.col,"message":self.message,"fix":self.fix}

@dataclass
class LintResult:
    file:str; issues:List[LintIssue]=field(default_factory=list)
    @property
    def errors(self): return sum(1 for i in self.issues if i.severity=="error")
    @property
    def warnings(self): return sum(1 for i in self.issues if i.severity=="warning")
    def to_dict(self): return {"file":self.file,"errors":self.errors,"warnings":self.warnings,
        "issues":[i.to_dict() for i in self.issues]}

@dataclass
class Rule:
    id:str; severity:str; pattern:re.Pattern; message:str; fix:str=""

_RULES=[
    Rule("GODOT3_YIELD","error",re.compile(r'\byield\s*\('),
         "yield() is Godot 3 — invalid in Godot 4","Replace with: await signal_name"),
    Rule("GODOT3_CONNECT","error",re.compile(r'\.connect\s*\(\s*["\']'),
         "String connect() is Godot 3","Use: my_signal.connect(_handler)"),
    Rule("GODOT3_CHANGE_SCENE","error",re.compile(r'get_tree\(\)\.change_scene\s*\('),
         "change_scene() removed in Godot 4","Use: get_tree().change_scene_to_file('res://...')"),
    Rule("GODOT3_SETGET","error",re.compile(r'\bsetget\b'),
         "setget is Godot 3","Use property with get:/set: in Godot 4"),
    Rule("GODOT3_KINEMATIC","error",re.compile(r'\bKinematicBody2D\b|\bKinematicBody\b'),
         "KinematicBody renamed to CharacterBody2D/3D in Godot 4","extends CharacterBody2D"),
    Rule("GODOT3_ONREADY","error",re.compile(r'\bonready\s+var\b'),
         "onready is Godot 3","Use: @onready var"),
    Rule("GODOT3_EXPORT","warning",re.compile(r'\bexport\s+var\b'),
         "export var is Godot 3","Use: @export var"),
    Rule("SAFETY_PRINT","info",re.compile(r'^\s*print\s*\('),
         "print() in production code","Use push_warning() / push_error() for diagnostics"),
    Rule("PERF_GETNODE_PROCESS","warning",re.compile(r'get_node\('),
         "get_node() call — ensure not called every frame","Cache in @onready var"),
    Rule("STYLE_TODO","info",re.compile(r'\bTODO\b|\bFIXME\b|\bHACK\b',re.IGNORECASE),
         "TODO/FIXME comment — resolve before shipping",""),
    Rule("STYLE_NO_TYPE","info",re.compile(r'^\s*var\s+\w+\s*=[^:=]'),
         "var without type hint","Add: var x: int = 5"),
    Rule("STYLE_EMPTY_FUNC","info",re.compile(r'func \w+\([^)]*\)[^:]*:\s*\n\s*pass\b'),
         "Function body is just pass","Implement or remove"),
]

def lint_file(content:str,file_path:str="")->LintResult:
    result=LintResult(file=file_path); lines=content.split("\n")
    for rule in _RULES:
        for i,line in enumerate(lines,1):
            if line.strip().startswith("#") and rule.id!="STYLE_TODO": continue
            m=rule.pattern.search(line)
            if m: result.issues.append(LintIssue(rule=rule.id,severity=rule.severity,
                line=i,col=m.start()+1,message=rule.message,fix=rule.fix))
    return result

def lint_files(files:Dict[str,str])->List[LintResult]:
    return [lint_file(c,p) for p,c in files.items() if p.endswith((".gd",".gdshader"))]

def lint_summary(results:List[LintResult])->Dict[str,Any]:
    return {"total_errors":sum(r.errors for r in results),
            "total_warnings":sum(r.warnings for r in results),
            "files_checked":len(results),
            "files_with_issues":len([r for r in results if r.issues]),
            "files":[r.to_dict() for r in results if r.issues],
            "passed":all(r.errors==0 for r in results)}


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — GDScript Type Hint Enforcer (Feature 18)
# ═══════════════════════════════════════════════════════════════════════════════

import re as _re
from typing import Dict as _Dict, Tuple as _Tuple, List as _List

# Heuristic type-inference map: RHS pattern → inferred type
_RHS_TYPE_HINTS: _List[_Tuple[_re.Pattern, str]] = [
    (_re.compile(r'^\s*-?\d+\s*$'),                             "int"),
    (_re.compile(r'^\s*-?\d+\.\d+\s*$'),                       "float"),
    (_re.compile(r'^\s*"[^"]*"\s*$|^\s*\'[^\']*\'\s*$'),       "String"),
    (_re.compile(r'^\s*(?:true|false)\s*$'),                    "bool"),
    (_re.compile(r'^\s*\[\s*\]'),                               "Array"),
    (_re.compile(r'^\s*\{\s*\}'),                               "Dictionary"),
    (_re.compile(r'^\s*Vector2\s*\('),                          "Vector2"),
    (_re.compile(r'^\s*Vector3\s*\('),                          "Vector3"),
    (_re.compile(r'^\s*Color\s*\('),                            "Color"),
    (_re.compile(r'^\s*Rect2\s*\('),                            "Rect2"),
    (_re.compile(r'^\s*Transform2D\s*\('),                      "Transform2D"),
    (_re.compile(r'^\s*Basis\s*\('),                            "Basis"),
    (_re.compile(r'^\s*Quaternion\s*\('),                       "Quaternion"),
    (_re.compile(r'^\s*NodePath\s*\('),                         "NodePath"),
    (_re.compile(r'^\s*preload\s*\('),                          "Resource"),
]

_VAR_NO_HINT = _re.compile(r'^(\s*)((?:@onready\s+)?(?:@export\s+)?var\s+\w+)\s*=\s*(.+)$')
_VAR_HAS_HINT = _re.compile(r'var\s+\w+\s*:\s*\w+')
_FUNC_RETURN  = _re.compile(r'^(\s*func\s+\w+\([^)]*\))\s*(->\s*\S+)?(\s*:)')
_FUNC_PARAM   = _re.compile(r'(\w+)(?:\s*:\s*\w+)?(?:\s*=\s*[^,)]+)?')


def _infer_type(rhs: str) -> str:
    """Infer GDScript type from RHS expression. Returns empty string if unknown."""
    for pattern, hint in _RHS_TYPE_HINTS:
        if pattern.match(rhs.strip()):
            return hint
    return ""


def enforce_type_hints(content: str, file_path: str = "") -> _Tuple[str, _List[str]]:
    """
    Rewrite GDScript source to add type hints where they can be inferred.

    Returns (rewritten_content, list_of_changes).
    """
    lines = content.splitlines(keepends=True)
    changes: _List[str] = []
    out_lines: _List[str] = []

    for i, line in enumerate(lines, 1):
        stripped = line.rstrip('\n')

        # Skip comment lines
        if stripped.strip().startswith("#"):
            out_lines.append(line)
            continue

        # ── Untyped var declarations ───────────────────────────────────────
        m = _VAR_NO_HINT.match(stripped)
        if m and not _VAR_HAS_HINT.search(stripped):
            indent, decl_part, rhs = m.group(1), m.group(2), m.group(3)
            inferred = _infer_type(rhs)
            if inferred:
                new_line = f"{decl_part}: {inferred} = {rhs}"
                out_lines.append(indent + new_line + "\n")
                changes.append(f"L{i}: added ': {inferred}' to '{decl_part.strip()}'")
                continue

        out_lines.append(line)

    return "".join(out_lines), changes


def enforce_type_hints_batch(files: _Dict[str, str]) -> _Dict[str, _Tuple[str, _List[str]]]:
    """
    Apply enforce_type_hints to a dict of {filepath: content}.
    Returns {filepath: (rewritten_content, changes)}.
    """
    result: _Dict[str, _Tuple[str, _List[str]]] = {}
    for path, content in files.items():
        if path.endswith(".gd"):
            rewritten, changes = enforce_type_hints(content, path)
            result[path] = (rewritten, changes)
    return result
