"""
core/tscn_parser.py
=====================
Parses Godot 4 .tscn (text scene) files into structured Python dicts.
Used to include scene tree JSON in build responses — Prosper v5.4.

.tscn format reference:
  [gd_scene load_steps=N format=3 uid="uid://..."]
  [ext_resource type="Script" path="res://..." id="N"]
  [sub_resource type="..." id="N"]
  [node name="NodeName" type="NodeType" parent="."]
    property = value
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class TscnNode:
    name: str
    node_type: str
    parent: str                          # "." = root's parent, "" = root
    script_path: Optional[str] = None
    properties: Dict[str, str] = field(default_factory=dict)
    children: List["TscnNode"] = field(default_factory=list)

    def full_path(self) -> str:
        if self.parent in (".", ""):
            return self.name
        return f"{self.parent}/{self.name}"


@dataclass
class TscnScene:
    root_node: Optional[TscnNode]
    all_nodes: List[TscnNode]
    ext_resources: List[Dict[str, str]]
    sub_resources: List[Dict[str, str]]
    node_count: int
    script_count: int


# ── Parsing ───────────────────────────────────────────────────────────────────

_HEADER_RE       = re.compile(r"\[gd_scene([^\]]*)\]")
_EXT_RES_RE      = re.compile(r"\[ext_resource([^\]]*)\]")
_SUB_RES_RE      = re.compile(r"\[sub_resource([^\]]*)\]")
_NODE_RE         = re.compile(r"\[node([^\]]*)\]")
_ATTR_RE         = re.compile(r'(\w+)="([^"]*)"')
_PROP_RE         = re.compile(r'^(\w[\w./]*)\s*=\s*(.+)$')


def _parse_attrs(attr_str: str) -> Dict[str, str]:
    """Parse key="value" pairs from a section header string."""
    return dict(_ATTR_RE.findall(attr_str))


def _parse_section_attrs(header: str) -> Dict[str, str]:
    """Also handles unquoted values like type=Script."""
    attrs: Dict[str, str] = {}
    for part in re.finditer(r'(\w+)=(?:"([^"]*)"|(\S+))', header):
        key = part.group(1)
        val = part.group(2) if part.group(2) is not None else part.group(3)
        attrs[key] = val
    return attrs


def parse_tscn_string(content: str) -> TscnScene:
    """Parse a .tscn file string into a TscnScene."""
    lines = content.splitlines()
    ext_resources: List[Dict[str, str]] = []
    sub_resources: List[Dict[str, str]] = []
    all_nodes: List[TscnNode] = []
    current_node: Optional[TscnNode] = None
    current_props: Dict[str, str] = {}

    def flush_node():
        nonlocal current_node, current_props
        if current_node:
            current_node.properties = current_props.copy()
            # Detect script reference
            for k, v in current_props.items():
                if k == "script" and "ExtResource" in v:
                    # Find the ext_resource with this id
                    id_match = re.search(r'"(\w+)"', v)
                    if id_match:
                        res_id = id_match.group(1)
                        for er in ext_resources:
                            if er.get("id") == res_id and er.get("type") == "Script":
                                current_node.script_path = er.get("path")
            all_nodes.append(current_node)
        current_node = None
        current_props = {}

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        # Multi-line section headers
        if line.startswith("[") and not line.endswith("]"):
            full = line
            while i + 1 < len(lines) and not full.rstrip().endswith("]"):
                i += 1
                full += " " + lines[i].rstrip()
            line = full

        if line.startswith("[ext_resource"):
            flush_node()
            attrs = _parse_section_attrs(line[1:line.rfind("]")])
            ext_resources.append(attrs)

        elif line.startswith("[sub_resource"):
            flush_node()
            attrs = _parse_section_attrs(line[1:line.rfind("]")])
            sub_resources.append(attrs)

        elif line.startswith("[node"):
            flush_node()
            attrs = _parse_section_attrs(line[1:line.rfind("]")])
            current_node = TscnNode(
                name=attrs.get("name", "Unknown"),
                node_type=attrs.get("type", "Node"),
                parent=attrs.get("parent", ""),
            )
            current_props = {}

        elif line.startswith("[") and not line.startswith("[gd_scene"):
            flush_node()

        elif current_node is not None and "=" in line:
            m = _PROP_RE.match(line)
            if m:
                current_props[m.group(1)] = m.group(2).strip()

        i += 1

    flush_node()

    # Build tree structure
    node_map: Dict[str, TscnNode] = {}
    root: Optional[TscnNode] = None

    for node in all_nodes:
        node_map[node.full_path()] = node
        if node.parent in ("", ".") and root is None:
            root = node

    # Assign children
    for node in all_nodes:
        if node is root:
            continue
        parent_path = node.parent if node.parent not in (".", "") else (root.name if root else "")
        parent_node = node_map.get(parent_path)
        if parent_node:
            parent_node.children.append(node)

    script_count = sum(1 for n in all_nodes if n.script_path)

    return TscnScene(
        root_node=root,
        all_nodes=all_nodes,
        ext_resources=ext_resources,
        sub_resources=sub_resources,
        node_count=len(all_nodes),
        script_count=script_count,
    )


def parse_tscn_file(path: str) -> TscnScene:
    """Read a .tscn file and parse it."""
    content = Path(path).read_text(encoding="utf-8")
    return parse_tscn_string(content)


# ── Serialization ─────────────────────────────────────────────────────────────

def _node_to_dict(node: TscnNode) -> dict:
    return {
        "name":        node.name,
        "type":        node.node_type,
        "parent":      node.parent,
        "script":      node.script_path,
        "properties":  node.properties,
        "children":    [_node_to_dict(c) for c in node.children],
    }


def scene_to_dict(scene: TscnScene) -> dict:
    """Convert TscnScene to a JSON-serializable dict with nested children tree."""
    return {
        "node_count":    scene.node_count,
        "script_count":  scene.script_count,
        "ext_resources": scene.ext_resources,
        "sub_resources": scene.sub_resources,
        "tree":          _node_to_dict(scene.root_node) if scene.root_node else None,
    }


def scene_to_tree_text(scene: TscnScene, indent: int = 0) -> str:
    """Human-readable text tree: 'Player → CharacterBody2D → CollisionShape2D'"""
    lines: List[str] = []

    def _render(node: TscnNode, depth: int) -> None:
        prefix = "  " * depth + ("└─ " if depth > 0 else "")
        script_tag = f" [{node.script_path.split('/')[-1]}]" if node.script_path else ""
        lines.append(f"{prefix}{node.name} ({node.node_type}){script_tag}")
        for child in node.children:
            _render(child, depth + 1)

    if scene.root_node:
        _render(scene.root_node, 0)
    return "\n".join(lines)
