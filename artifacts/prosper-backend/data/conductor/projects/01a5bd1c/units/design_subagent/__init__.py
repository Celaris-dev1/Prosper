"""
Design Subagent package.

Exposes DesignAgent and get_design_spec for downstream consumers.
"""

from .design_agent import DesignAgent, get_design_spec, GENRES, DEFAULT_GENRE

__all__ = ["DesignAgent", "get_design_spec", "GENRES", "DEFAULT_GENRE"]