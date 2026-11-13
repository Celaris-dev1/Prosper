#!/bin/bash
# Copy the three.js runtime source (packs/module/threejs-runtime/src) into every template seed and template that ships a
# copy of it, so a runtime fix reaches every three.js template. Run from artifacts/prosper-backend.
set -e
SRC=packs/module/threejs-runtime/src
n=0
for d in $(find conductor/skill_seeds data/skills -type d -name runtime -path "*threejs__*"); do
  [ -f "$d/Game.js" ] || continue
  cp "$SRC"/*.js "$SRC"/package.json "$d"/ 2>/dev/null || cp "$SRC"/*.js "$d"/
  n=$((n+1))
done
echo "runtime synced into $n template copies"
