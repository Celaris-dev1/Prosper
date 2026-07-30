"""Prosper Conductor — orchestrates Prosper to build SaaS-scale projects.

The Conductor sits one layer above the orchestrator. It decomposes a product
spec into a DAG of small buildable units, each one inside Prosper's real
capability ceiling, then drives the orchestrator unit-by-unit while keeping
the human in the loop at every gate.
"""
__version__ = "2.7.0"
