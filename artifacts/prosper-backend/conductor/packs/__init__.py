"""Packs: versioned, licensed, verified units of reuse.

A pack is a template (a whole game), an add-on (a feature), an asset set, a skill (build guidance) or a
service (a backend module). Each carries a ``pack.json`` manifest: identity, semver version, engine,
dependencies, license record, verification record, and customisation knobs. See ``manifest.py``.

    python -m conductor.packs list|validate|migrate|licenses|regress
"""
