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
