"""Judging layer: blind pairwise comparison, single-build critic, vision yes/no checks and verdict
records over frames captured from a built game.

The structure follows ideas documented in Docs/GENEX-ANALYSIS.md (blind A/B with shuffled positions,
no numeric scores, the better build's defects listed verbatim for the builder, unmeasured is never a
pass). Prompts here are written for Prosper's 2D games, not copied.
"""
