#!/bin/bash
# Head-to-head rerun: the ten briefs in swarm/specs/h2h-raw.json, raw pipeline (templates OFF), with every quality switch that is off by default turned ON.
# Usage: bash swarm/h2h_run.sh        (keys come from the environment / .env, never from this file)
cd "$(dirname "$0")/.."
export PROSPER_TEMPLATE_FIRST=0        # raw: no template seed
export PROSPER_BRIEF_GUARD=1           # brief lint, title fix, retrieval isolation (stops another project's title leaking in)
export PROSPER_BRIEF_VISION=1          # look at the brief's reference shots
export PROSPER_VISUAL_JUDGE=1          # screenshot judge during the play gate
export PROSPER_VISUAL_GATE=1           # a game that plays but looks bad (black, flat, empty) goes to repair as "ugly-look"
export PROSPER_JUDGE_MODE=gate         # blind look judge decides, not just advises
export PROSPER_LOOK_GATE=gate          # works-but-below-the-look-bar builds get a polish round
export PROSPER_CROSS_REFERENCES=1      # reference packs (already default)
export SWARM_PARALLEL=${SWARM_PARALLEL:-5}
exec bash swarm/ensure.sh h2h swarm/specs/h2h-raw.json
