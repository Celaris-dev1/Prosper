"""The one esbuild invocation shared by the L1 integration bundle check and
the merger. They used to differ (L1: latest esbuild, no loaders or defines;
merger: esbuild 0.21.5 parsing .js as TS with process.env defined), so a unit
could pass L1 and still fail to bundle at merge, or the reverse."""
from __future__ import annotations

ESBUILD = "esbuild@0.21.5"


def esbuild_cmd(npx: str, entry: str, outfile: str) -> list[str]:
    return [
        npx, "--yes", ESBUILD, entry, "--bundle",
        "--format=esm", "--external:phaser", f"--outfile={outfile}",
        "--loader:.ts=ts", "--loader:.tsx=tsx",
        # Units write TS syntax in .js files; TS is a superset.
        "--loader:.js=ts", "--loader:.mjs=ts",
        # Browser code reading process.env.X must not throw at runtime.
        "--define:process.env={}",
        "--log-limit=0",
    ]


def esbuild_env(units_root) -> dict:
    """Environment for esbuild runs over a units tree. NODE_PATH=<units root>
    resolves bare sibling-unit specifiers ('level_data_system/systems/x',
    a1bceab2 grid_system) the way the per-unit L1 import check already
    accepts them, instead of failing the integration bundle as a missing
    npm package that only the owning unit (not integration_pass) can fix."""
    import os
    env = dict(os.environ)
    env["NODE_PATH"] = os.pathsep.join(p for p in (str(units_root), env.get("NODE_PATH", "")) if p)
    return env
