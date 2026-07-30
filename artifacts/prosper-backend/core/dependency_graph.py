"""
core/dependency_graph.py — GDScript/JS/Lua dependency DAG
Parses imports to build a directed graph. Used by the build cache to determine
which files need re-verification when a patch touches specific files.
"""
from __future__ import annotations
import re
from collections import defaultdict, deque
from pathlib import Path
from typing import Dict, List, Set

_GD_PRELOAD=re.compile(r'preload\(["\']([^"\']+)["\']\)')
_GD_LOAD=re.compile(r'\bload\(["\']([^"\']+)["\']\)')
_GD_EXTENDS=re.compile(r'^extends\s+"([^"]+)"',re.MULTILINE)
_JS_IMPORT=re.compile(r'import\s+(?:.+\s+from\s+)?["\']([^"\']+)["\']')
_JS_REQUIRE=re.compile(r'require\(["\']([^"\']+)["\']\)')
_LUA_REQUIRE=re.compile(r'require\(["\']([^"\']+)["\']\)')

def _gd_deps(content,path=""):
    deps=[]
    for pat in (_GD_PRELOAD,_GD_LOAD,_GD_EXTENDS):
        for m in pat.finditer(content):
            v=m.group(1)
            if v.startswith("res://"): deps.append(v)
            elif v.endswith((".gd",".tscn")): deps.append("res://"+v)
    return list(dict.fromkeys(deps))

def _js_deps(content,path=""):
    deps=[]
    for pat in (_JS_IMPORT,_JS_REQUIRE):
        for m in pat.finditer(content):
            v=m.group(1)
            if not v.startswith(("http","//")): deps.append(v)
    return list(dict.fromkeys(deps))

_EXT={".gd":_gd_deps,".js":_js_deps,".ts":_js_deps,
      ".lua":lambda c,p:[m.group(1) for m in _LUA_REQUIRE.finditer(c)]}

class DependencyGraph:
    def __init__(self):
        self._deps:Dict[str,Set[str]]=defaultdict(set)
        self._rdeps:Dict[str,Set[str]]=defaultdict(set)

    def add_file(self,path:str,content:str):
        fn=_EXT.get(Path(path).suffix.lower())
        if not fn: return
        for dep in fn(content,path):
            self._deps[path].add(dep); self._rdeps[dep].add(path)

    def build_from_files(self,files:Dict[str,str])->"DependencyGraph":
        for p,c in files.items(): self.add_file(p,c)
        return self

    def dependents_of(self,path:str,transitive=True)->Set[str]:
        if not transitive: return set(self._rdeps.get(path,set()))
        visited:Set[str]=set(); q=deque([path])
        while q:
            node=q.popleft()
            for p in self._rdeps.get(node,set()):
                if p not in visited: visited.add(p); q.append(p)
        return visited

    def files_needing_reverification(self,changed:Set[str])->Set[str]:
        affected=set(changed)
        for p in changed: affected|=self.dependents_of(p,transitive=True)
        return affected

    def to_dict(self)->dict:
        return {"nodes":list(set(list(self._deps)+list(self._rdeps))),
                "edges":[{"from":s,"to":d} for s,ds in self._deps.items() for d in ds]}

    def cycle_check(self)->List[List[str]]:
        cycles=[]; visited:Set[str]=set(); path_set:Set[str]=set()
        def dfs(n,trail):
            visited.add(n); path_set.add(n); trail=trail+[n]
            for dep in self._deps.get(n,set()):
                if dep not in visited: dfs(dep,trail)
                elif dep in path_set:
                    i=trail.index(dep); cycles.append(trail[i:]+[dep])
            path_set.discard(n)
        for n in list(self._deps):
            if n not in visited: dfs(n,[])
        return cycles
