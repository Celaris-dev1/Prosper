import json
from typing import Dict, List, Set, Optional

class DependencyGraph:
    """Represents and validates the dependency graph of game systems."""

    def __init__(self, graph_data: Optional[Dict] = None):
        self.graph: Dict[str, List[str]] = graph_data or {}
        self._reverse_graph: Dict[str, List[str]] = {}
        self._compute_reverse_graph()

    def _compute_reverse_graph(self) -> None:
        """Compute reverse adjacency list for topological sort."""
        self._reverse_graph = {node: [] for node in self.graph}
        for node, deps in self.graph.items():
            for dep in deps:
                if dep not in self._reverse_graph:
                    self._reverse_graph[dep] = []
                self._reverse_graph[dep].append(node)

    def add_dependency(self, node: str, dependency: str) -> None:
        """Add a dependency edge from node to dependency."""
        if node not in self.graph:
            self.graph[node] = []
        if dependency not in self.graph[node]:
            self.graph[node].append(dependency)
        self._compute_reverse_graph()

    def get_dependencies(self, node: str) -> List[str]:
        """Return direct dependencies of a node."""
        return self.graph.get(node, [])

    def get_dependents(self, node: str) -> List[str]:
        """Return nodes that depend on this node."""
        return self._reverse_graph.get(node, [])

    def topological_sort(self) -> List[str]:
        """Return a topological ordering of nodes (Kahn's algorithm)."""
        in_degree = {node: 0 for node in self.graph}
        for node in self.graph:
            for dep in self.graph[node]:
                in_degree[dep] = in_degree.get(dep, 0) + 1

        queue = [node for node in in_degree if in_degree[node] == 0]
        result = []
        while queue:
            node = queue.pop(0)
            result.append(node)
            for dependent in self.get_dependents(node):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)
        if len(result) != len(self.graph):
            raise ValueError("Cycle detected in dependency graph")
        return result

    def detect_cycles(self) -> List[List[str]]:
        """Detect and return all cycles in the graph."""
        cycles = []
        visited = set()
        path = []

        def dfs(node: str) -> None:
            visited.add(node)
            path.append(node)
            for dep in self.get_dependencies(node):
                if dep in path:
                    idx = path.index(dep)
                    cycles.append(path[idx:])
                elif dep not in visited:
                    dfs(dep)
            path.pop()

        for node in self.graph:
            if node not in visited:
                dfs(node)
        return cycles

    def to_json(self) -> str:
        """Serialize the graph to JSON."""
        return json.dumps(self.graph, indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> 'DependencyGraph':
        """Deserialize the graph from JSON."""
        return cls(json.loads(json_str))