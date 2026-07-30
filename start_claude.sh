#!/bin/bash
cd "$(dirname "$0")"
export ANTHROPIC_BASE_URL="http://localhost:4000"
export ANTHROPIC_API_KEY="sk-anything"
export ANTHROPIC_MODEL="ultra"
claude --dangerously-skip-permissions "$@"
