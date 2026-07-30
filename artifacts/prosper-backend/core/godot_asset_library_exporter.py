"""
core/godot_asset_library_exporter.py
=======================================
Generates the Godot Asset Library submission package for the Prosper plugin.
Prosper v5.4
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class AssetLibrarySubmission:
    plugin_name: str
    description: str
    version: str
    godot_version: str
    license: str
    category: str
    tags: List[str]
    icon_path: str
    screenshots: List[str] = field(default_factory=list)


def generate_plugin_cfg(version: str = "5.4") -> str:
    return f"""[plugin]

name="Prosper"
description="AI-powered game development assistant. Bidirectional editor control, autonomous error fixing, live ops planning, and real-time game debugging from the Prosper backend."
author="Prosper AI"
version="{version}"
script="plugin.gd"
"""


def generate_asset_library_description(version: str = "5.4") -> str:
    return f"""# Prosper Editor Plugin v{version}

**Prosper** connects your Godot project to the Prosper AI backend for autonomous game development, debugging, and live ops.

## Features

- **Bidirectional Scene Control** — Open scenes, select nodes, set properties, play/stop — all from the Prosper backend
- **Autonomous Error Fixing** — LSP errors auto-detected and patched via AI without leaving your project
- **Real-Time Debugging** — GDScript linter, profiler, and memory inspector built into the dock
- **Headless Test Driver** — Run automated gameplay tests via the plugin WebSocket (replaces Puppeteer)
- **Scene Tree Streaming** — Full scene tree JSON sent to backend on every build
- **Live Op Event Sync** — Backend triggers in-game events directly during live ops calendar execution

## Setup

1. Copy `addons/prosper/` into your project's `addons/` folder
2. Enable the plugin: **Project → Project Settings → Plugins → Prosper → Enable**
3. Start the Prosper backend: `python main.py`
4. The Prosper dock appears — connection status shown at top

## Requirements

- Godot 4.2+
- Prosper backend v{version}+ running on `localhost:8000` (configurable)

## Links

- [Prosper GitHub](https://github.com/prosper-ai/prosper)
- [Documentation](https://docs.prosper.ai)
- [Discord](https://discord.gg/prosper)
"""


def generate_submission_checklist() -> str:
    return """# Godot Asset Library Submission Checklist

## Before Submitting

- [ ] Plugin version number matches `plugin.cfg`
- [ ] `plugin.cfg` has correct `name`, `description`, `author`, `version`
- [ ] Plugin tested on Godot 4.2+
- [ ] No hard-coded localhost URLs (use plugin settings)
- [ ] All GDScript files pass Godot's built-in script checker
- [ ] README_PLUGIN.md is complete and accurate
- [ ] Icon is 64x64 PNG
- [ ] At least 1 screenshot showing the dock in action

## Asset Library Fields

| Field | Value |
|-------|-------|
| Category | Tools |
| Tags | ai, automation, debugging, editor-plugin |
| License | MIT |
| Godot Version | 4.2+ |
| Repository URL | https://github.com/prosper-ai/prosper |

## Submission URL

https://godotengine.org/asset-library/asset/submit

## After Submission

- Review takes 1-5 business days
- Monitor email for approval or revision requests
- Asset Library listing appears at: https://godotengine.org/asset-library/asset/[ID]
"""


def generate_readme_plugin() -> str:
    return """# Prosper Godot Plugin

Connects your Godot 4 project to the Prosper AI backend for autonomous game development.

## Installation

1. Download or clone this repository
2. Copy `addons/prosper/` into your project's `addons/` folder
3. Open Godot → Project Settings → Plugins → Enable "Prosper"

## Configuration

In the Prosper dock:
- **Backend URL**: Default `http://localhost:8000` — change if running remotely
- **Auto-Fix**: Toggle automatic error patching on LSP errors
- **Session**: Unique session ID for multi-project setups

## Commands Available from Backend

| Command | Effect |
|---------|--------|
| `open_scene` | Open a scene by path |
| `select_node` | Select a node in the Scene dock |
| `set_property` | Set a node property value |
| `play` | Start the game from the main scene |
| `stop` | Stop the running game |
| `focus_node` | Focus the Inspector on a node |
| `screenshot` | Capture the current viewport as PNG |
| `press_action` | Simulate an input action |
| `assert_node_property` | Assert a node property value for tests |

## Requirements

- Godot 4.2+
- Prosper backend v5.4+
"""


def generate_submission_package(
    version: str = "5.4",
    output_dir: str = ".",
) -> Dict[str, str]:
    """Generate all Asset Library submission files."""
    return {
        "addons/prosper/plugin.cfg":        generate_plugin_cfg(version),
        "asset_library_description.md":     generate_asset_library_description(version),
        "submission_checklist.md":          generate_submission_checklist(),
        "README_PLUGIN.md":                 generate_readme_plugin(),
    }
