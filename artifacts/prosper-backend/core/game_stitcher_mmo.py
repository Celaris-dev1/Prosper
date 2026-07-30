"""
core/game_stitcher_mmo.py
==========================
Multi-root ZIP Stitcher — assembles all generated artifacts (backend services,
Godot project, UI architecture files, balance report, economy report, docs)
into a single well-structured ZIP archive ready for hand-off to the dev team.
"""
from __future__ import annotations

import io
import json
import os
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

from core.gdd_parser import GDDBuildSpec
from core.mmo_backend_generator import BackendOutput
from core.game_ui_architect import UIArchitecturePlan
from core.game_balance_validator import BalanceReport
from core.economy_simulator import ProgressionReport
from typing import Any


# ── Stitch result ─────────────────────────────────────────────────────────────

@dataclass
class StitchResult:
    zip_bytes: bytes
    manifest: Dict[str, List[str]]      # root -> [file_paths]
    total_files: int
    roots: List[str]
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "generated_at": self.generated_at,
            "total_files": self.total_files,
            "roots": self.roots,
            "manifest": self.manifest,
        }


# ── File tree builders ─────────────────────────────────────────────────────────

def _backend_files(backend: Optional[BackendOutput]) -> Dict[str, str]:
    if backend is None:
        return {}
    return backend.all_files()


def _godot_files(godot_files: Optional[Dict[str, str]]) -> Dict[str, str]:
    if godot_files is None:
        return {}
    return {f"godot/{path}": content for path, content in godot_files.items()}


def _ui_files(ui_plan: Optional[UIArchitecturePlan]) -> Dict[str, str]:
    if ui_plan is None:
        return {}
    files: Dict[str, str] = {}
    if ui_plan.zustand_store_code:
        files["frontend/src/store.ts"] = ui_plan.zustand_store_code
    if ui_plan.ws_client_code:
        files["frontend/src/wsClient.ts"] = ui_plan.ws_client_code
    if ui_plan.types_code:
        files["frontend/src/types.ts"] = ui_plan.types_code
    if ui_plan.router_config:
        files["frontend/src/router.tsx"] = ui_plan.router_config
    # Architecture JSON
    files["frontend/architecture.json"] = json.dumps(ui_plan.to_dict(), indent=2)
    # Generate screen stubs
    for screen in ui_plan.screens:
        comp_name = screen.name.title().replace("_", "")
        files[f"frontend/src/screens/{comp_name}.tsx"] = _screen_stub(screen.name, comp_name,
                                                                       screen.store_slices,
                                                                       screen.websocket_events)
    return files


def _screen_stub(screen_name: str, comp_name: str,
                  store_slices: List[str], ws_events: List[str]) -> str:
    imports = ["import React from 'react';", "import { useStore } from '../store';"]
    hooks = [f"  const store = useStore();"]
    return f"""{chr(10).join(imports)}

// {comp_name} — auto-generated stub
// TODO: Implement this screen
// Store slices: {', '.join(store_slices) or 'none'}
// WebSocket events: {', '.join(ws_events) or 'none'}

export default function {comp_name}(): React.JSX.Element {{
{chr(10).join(hooks)}

  return (
    <div className="{screen_name.replace('_', '-')}-screen">
      <h1>{comp_name}</h1>
      <p>TODO: implement {screen_name}</p>
    </div>
  );
}}
"""


def _report_files(balance: Optional[BalanceReport],
                  economy: Optional[ProgressionReport]) -> Dict[str, str]:
    files: Dict[str, str] = {}
    if balance:
        files["reports/balance_report.json"] = json.dumps(balance.to_dict(), indent=2)
        files["reports/balance_summary.md"] = _balance_md(balance)
    if economy:
        files["reports/economy_report.json"] = json.dumps(economy.to_dict(), indent=2)
        files["reports/economy_summary.md"] = _economy_md(economy)
    return files


def _balance_md(r: BalanceReport) -> str:
    flags_md = "\n".join(f"- {f}" for f in r.flags) or "- No issues detected"
    dominant_md = ", ".join(r.dominant_units) or "none"
    under_md    = ", ".join(r.underperforming_units) or "none"
    return f"""# Balance Report — {r.game_title}

**Genre:** {r.genre}
**Simulations run:** {r.simulations_run:,}
**Units tested:** {', '.join(r.units_tested)}

## TTK Analysis
- Minimum TTK: {r.ttk_range[0]:.1f}s
- Maximum TTK: {r.ttk_range[1]:.1f}s
- Recommended range: {r.ttk_recommended[0]:.0f}s – {r.ttk_recommended[1]:.0f}s

## Unit Balance
- **Dominant units** (win rate >70%): {dominant_md}
- **Underperforming units** (win rate <30%): {under_md}

## Flags
{flags_md}

## Recommendations
{r.llm_recommendations}
"""


def _economy_md(r: ProgressionReport) -> str:
    flags_md = "\n".join(f"- {f}" for f in r.flags) or "- No issues detected"
    cliff_md = ", ".join(f"Day {d}" for d in r.progression_cliff_days) or "none"
    return f"""# Economy Report — {r.game_title}

**Genre:** {r.genre}
**Simulation:** {r.simulation_days} days, {r.player_count} players

## Economy Health
- **Inflation detected:** {'⚠️ YES' if r.inflation_detected else '✅ No'}
- **Deflation detected:** {'⚠️ YES' if r.deflation_detected else '✅ No'}
- **Gini coefficient:** {r.final_gini:.3f} (0=equal, 1=monopoly)
- **Pay-to-win leverage:** {r.pay_to_win_leverage:.2f} (0=none, 1=extreme)

## Progression
- **Cliffs detected:** {cliff_md}

## Resource Flows
- **Taps (sources):** {', '.join(r.resource_taps)}
- **Sinks:** {', '.join(r.resource_sinks)}

## Flags
{flags_md}

## Recommendations
{r.llm_recommendations}
"""


def _root_readme(spec: GDDBuildSpec) -> str:
    return f"""# {spec.title}

Generated by **Prosper AI Game Development Platform**

**Genre:** {spec.genre}
**Description:** {spec.description}

## Project Structure

```
{spec.title.lower().replace(' ', '-')}/
├── backend/          # Server-side microservices (FastAPI)
├── frontend/         # React + TypeScript UI
├── godot/            # Godot 4 client project
├── reports/          # Balance + economy analysis
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick Start

```bash
# 1. Copy and fill in environment variables
cp .env.example .env

# 2. Start all backend services
docker-compose up -d

# 3. Install frontend dependencies
cd frontend && npm install && npm run dev

# 4. Open Godot project
# Open godot/project.godot in Godot 4.3+
```

## Architecture

| Layer    | Tech                     |
|----------|--------------------------|
| Backend  | Python FastAPI, asyncio  |
| Database | PostgreSQL + Redis       |
| Frontend | React, Zustand, TypeScript |
| Client   | Godot 4                  |
| Protocol | WebSocket + REST         |

## Max Players
{spec.max_players:,} concurrent

## Tick Rate
{spec.tick_rate_ms}ms server tick

---
*Generated {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")} by Prosper v5.0*
"""


def _vite_config(spec: GDDBuildSpec) -> str:
    return """import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
      '/ws': {
        target: 'ws://localhost:8001',
        ws: true,
      },
    },
  },
});
"""


def _package_json(spec: GDDBuildSpec) -> str:
    name = spec.title.lower().replace(" ", "-")
    return json.dumps({
        "name": name,
        "version": "1.0.0",
        "private": True,
        "scripts": {
            "dev": "vite",
            "build": "tsc && vite build",
            "preview": "vite preview",
            "typecheck": "tsc --noEmit",
        },
        "dependencies": {
            "react": "^18.3.0",
            "react-dom": "^18.3.0",
            "react-router-dom": "^6.22.0",
            "zustand": "^4.5.0",
            "immer": "^10.0.3",
        },
        "devDependencies": {
            "@types/react": "^18.3.0",
            "@types/react-dom": "^18.3.0",
            "@vitejs/plugin-react": "^4.2.0",
            "typescript": "^5.4.0",
            "vite": "^5.2.0",
        },
    }, indent=2)


def _tsconfig_frontend() -> str:
    return json.dumps({
        "compilerOptions": {
            "target": "ES2020",
            "lib": ["ES2020", "DOM", "DOM.Iterable"],
            "module": "ESNext",
            "moduleResolution": "bundler",
            "allowImportingTsExtensions": True,
            "resolveJsonModule": True,
            "isolatedModules": True,
            "noEmit": True,
            "jsx": "react-jsx",
            "strict": True,
            "noUnusedLocals": True,
            "noUnusedParameters": True,
            "noFallthroughCasesInSwitch": True,
        },
        "include": ["src"],
        "references": [{"path": "./tsconfig.node.json"}],
    }, indent=2)


# ── Main stitch function ──────────────────────────────────────────────────────

def stitch_project(
    spec: GDDBuildSpec,
    backend: Optional[BackendOutput] = None,
    godot_files: Optional[Dict[str, str]] = None,
    ui_plan: Optional[UIArchitecturePlan] = None,
    balance: Optional[BalanceReport] = None,
    economy: Optional[ProgressionReport] = None,
    assets: Optional[Any] = None,  # Phase C3: AssetFetchResult
    ) -> StitchResult:
    """
    Combine all generated artifacts into a single ZIP archive.
    Returns StitchResult with zip bytes and manifest.
    """
    all_files: Dict[str, str] = {}
    project_name = spec.title.lower().replace(" ", "-")
    prefix = f"{project_name}/"

    # Root files
    all_files["README.md"] = _root_readme(spec)
    all_files["gdd_spec.json"] = json.dumps(spec.to_dict(), indent=2)

    # Backend
    backend_dict = _backend_files(backend)
    all_files.update(backend_dict)

    # Godot
    godot_dict = _godot_files(godot_files)
    all_files.update(godot_dict)

    # Frontend / UI
    ui_dict = _ui_files(ui_plan)
    all_files.update(ui_dict)

    # Vite + package.json
    all_files["frontend/vite.config.ts"]  = _vite_config(spec)
    all_files["frontend/package.json"]    = _package_json(spec)
    all_files["frontend/tsconfig.json"]   = _tsconfig_frontend()
    
    # Reports
    report_dict = _report_files(balance, economy)
    all_files.update(report_dict)
    # Assets (Phase C3)
    if assets and hasattr(assets, "assets"):
        for asset in assets.assets:
            try:
                rel_path = f"assets/{asset.filename}"
                if os.path.exists(asset.file_path):
                    with open(asset.file_path, "rb") as af:
                        all_files[rel_path] = af.read()
            except Exception as e:
                print(f"⚠️  Failed to add asset {asset.filename}: {e}")
    # Generate LICENSES.md
    # Generate LICENSES.md
    if assets.assets:
        from core.asset_router import AssetRouter
        router = AssetRouter()
        licenses_temp = "/tmp/prosper_licenses_temp.md"
        router.generate_licenses_file(assets.assets, licenses_temp)
        with open(licenses_temp, 'r') as lf:
            all_files["assets/LICENSES.md"] = lf.read()
        if os.path.exists(licenses_temp):
            os.remove(licenses_temp)
    # Build zip
    buf = io.BytesIO()
    manifest: Dict[str, List[str]] = {}
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_path, content in all_files.items():
            full_path = f"{prefix}{rel_path}"
            zf.writestr(full_path, content)
            # Manifest by root dir
            root = rel_path.split("/")[0] if "/" in rel_path else "root"
            manifest.setdefault(root, []).append(full_path)

    return StitchResult(
    zip_bytes=buf.getvalue(),
    manifest=manifest,
    total_files=len(all_files),
    roots=list(manifest.keys()),
    )


def _assets_files(assets: Optional[Any]) -> Dict[str, str]:
    """Phase C3: Convert AssetFetchResult to file dictionary."""
    if assets is None:
        return {}

    files: Dict[str, str] = {}

    # Add LICENSES.md for attribution
    if hasattr(assets, 'assets') and assets.assets:
        lines = [
            "# Asset Licenses",
            "",
            "This file lists all third-party assets used in this game and their licenses.",
            "",
        ]

        for asset in assets.assets:
            lines.append(f"## {asset.filename}")
            lines.append(f"- Source: {asset.source} ({asset.source_url})")
            lines.append(f"- License: {asset.license.value}")
            if asset.requires_attribution:
                lines.append("- Attribution Required: Yes")
            lines.append("")
    files["assets/LICENSES.md"] = "\n".join(lines)

    # Add placeholder for asset files (actual files are in the job temp dir)
    files["assets/.gitkeep"] = "# Assets will be downloaded separately"

    return files
