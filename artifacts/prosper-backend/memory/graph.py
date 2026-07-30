"""
GraphMemory — persistent graph-based memory using networkx and SQLite.
"""
from __future__ import annotations
import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import networkx as nx
    _HAS_NX = True
except ImportError:
    _HAS_NX = False


class GraphMemory:
    """
    Persistent graph memory that stores nodes and edges with attributes.
    Uses SQLite for persistence, with optional in-memory networkx graph.
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize GraphMemory.

        Args:
            db_path: Optional path to SQLite database. Defaults to data/graph_memory.db
        """
        self.db_path = db_path or str(Path(__file__).parent.parent / "data" / "graph_memory.db")
        self._graph = nx.DiGraph() if _HAS_NX else None
        self._initialized = False

        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        # Initialize database
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the SQLite database with required tables."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS graph_nodes (
                    id TEXT PRIMARY KEY,
                    attributes TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS graph_edges (
                    src TEXT NOT NULL,
                    dst TEXT NOT NULL,
                    attributes TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (src, dst)
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_nodes_id ON graph_nodes(id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_edges_src ON graph_edges(src)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_edges_dst ON graph_edges(dst)
            """)
            conn.commit()

        # Load existing data into networkx graph
        self._load_graph()
        self._initialized = True

    def _load_graph(self) -> None:
        """Load all nodes and edges from database into networkx graph."""
        if not _HAS_NX:
            return

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Load nodes
                cursor.execute("SELECT id, attributes FROM graph_nodes")
                for node_id, attrs_str in cursor.fetchall():
                    attrs = json.loads(attrs_str) if attrs_str else {}
                    self._graph.add_node(node_id, **attrs)

                # Load edges
                cursor.execute("SELECT src, dst, attributes FROM graph_edges")
                for src, dst, attrs_str in cursor.fetchall():
                    attrs = json.loads(attrs_str) if attrs_str else {}
                    self._graph.add_edge(src, dst, **attrs)

        except Exception as e:
            print(f"Warning: Failed to load graph memory: {e}")
            self._graph = nx.DiGraph() if _HAS_NX else None

    def add_node(self, node_id: str, **attrs) -> None:
        """
        Add a node to the graph.

        Args:
            node_id: Unique identifier for the node
            **attrs: Node attributes
        """
        if self._graph is not None:
            self._graph.add_node(node_id, **attrs)

        # Persist to database
        self._save_node(node_id, attrs)

    def _save_node(self, node_id: str, attrs: Dict[str, Any]) -> None:
        """Save a node to the database."""
        try:
            attrs_str = json.dumps(attrs)
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT OR REPLACE INTO graph_nodes (id, attributes) VALUES (?, ?)""",
                    (node_id, attrs_str)
                )
                conn.commit()
        except Exception as e:
            print(f"Warning: Failed to persist graph node: {e}")

    def add_edge(self, src: str, dst: str, **attrs) -> None:
        """
        Add an edge to the graph.

        Args:
            src: Source node ID
            dst: Destination node ID
            **attrs: Edge attributes
        """
        if self._graph is not None:
            self._graph.add_edge(src, dst, **attrs)

        # Persist to database
        self._save_edge(src, dst, attrs)

    def _save_edge(self, src: str, dst: str, attrs: Dict[str, Any]) -> None:
        """Save an edge to the database."""
        try:
            attrs_str = json.dumps(attrs)
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT OR REPLACE INTO graph_edges (src, dst, attributes) VALUES (?, ?, ?)""",
                    (src, dst, attrs_str)
                )
                conn.commit()
        except Exception as e:
            print(f"Warning: Failed to persist graph edge: {e}")

    def neighbors(self, node_id: str) -> List[str]:
        """
        Get the neighbors of a node.

        Args:
            node_id: Node identifier

        Returns:
            List of neighboring node IDs
        """
        if self._graph is None or node_id not in self._graph:
            # Try to get from database directly
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """SELECT dst FROM graph_edges WHERE src = ? UNION SELECT src FROM graph_edges WHERE dst = ?""",
                        (node_id, node_id)
                    )
                    return [row[0] for row in cursor.fetchall()]
            except Exception:
                return []
        return list(self._graph.neighbors(node_id))

    def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a node and its attributes.

        Args:
            node_id: Node identifier

        Returns:
            Dictionary of node attributes, or None if not found
        """
        if self._graph is not None and node_id in self._graph:
            return dict(self._graph.nodes[node_id])

        # Try to get from database directly
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT attributes FROM graph_nodes WHERE id = ?""",
                    (node_id,)
                )
                row = cursor.fetchone()
                if row and row[0]:
                    return json.loads(row[0])
        except Exception:
            pass

        return None

    def node_count(self) -> int:
        """Return the number of nodes in the graph."""
        if self._graph is not None:
            return self._graph.number_of_nodes()
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM graph_nodes")
                return cursor.fetchone()[0]
        except Exception:
            return 0

    def edge_count(self) -> int:
        """Return the number of edges in the graph."""
        if self._graph is not None:
            return self._graph.number_of_edges()
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM graph_edges")
                return cursor.fetchone()[0]
        except Exception:
            return 0

    def to_dict(self) -> Dict[str, Any]:
        """
        Export the graph as a dictionary.

        Returns:
            Dictionary with nodes and edges
        """
        if self._graph is None:
            # Load from database
            nodes = []
            edges = []
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT id, attributes FROM graph_nodes")
                    for node_id, attrs_str in cursor.fetchall():
                        attrs = json.loads(attrs_str) if attrs_str else {}
                        nodes.append({"id": node_id, **attrs})

                    cursor.execute("SELECT src, dst, attributes FROM graph_edges")
                    for src, dst, attrs_str in cursor.fetchall():
                        attrs = json.loads(attrs_str) if attrs_str else {}
                        edges.append({"src": src, "dst": dst, **attrs})
            except Exception:
                pass
            return {"nodes": nodes, "edges": edges}

        return {
            "nodes": [{"id": n, **d} for n, d in self._graph.nodes(data=True)],
            "edges": [{"src": u, "dst": v, **d} for u, v, d in self._graph.edges(data=True)],
        }

    async def flush(self) -> None:
        """
        Flush all in-memory graph data to persistent storage.
        This ensures all nodes and edges are saved to disk.
        """
        if self._graph is None:
            return

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Clear existing data
                cursor.execute("DELETE FROM graph_nodes")
                cursor.execute("DELETE FROM graph_edges")

                # Save all nodes
                for node_id, attrs in self._graph.nodes(data=True):
                    attrs_str = json.dumps(attrs)
                    cursor.execute(
                        """INSERT INTO graph_nodes (id, attributes) VALUES (?, ?)""",
                        (node_id, attrs_str)
                    )

                # Save all edges
                for src, dst, attrs in self._graph.edges(data=True):
                    attrs_str = json.dumps(attrs)
                    cursor.execute(
                        """INSERT INTO graph_edges (src, dst, attributes) VALUES (?, ?, ?)""",
                        (src, dst, attrs_str)
                    )

                conn.commit()
        except Exception as e:
            print(f"Error flushing graph memory: {e}")
            raise

    async def read_back_check(self, node_id: str) -> bool:
        """
        Perform a read-back verification to confirm data is persisted.

        Args:
            node_id: Node ID to check

        Returns:
            True if the node exists in persistent storage
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT COUNT(*) FROM graph_nodes WHERE id = ?""",
                    (node_id,)
                )
                count = cursor.fetchone()[0]
                return count > 0
        except Exception as e:
            print(f"Error during read-back check: {e}")
            return False
