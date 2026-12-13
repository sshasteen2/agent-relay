#!/usr/bin/env sh
# Short form of "python -m agent_relay ..." (macOS / Linux). Example: ./relay nudge
exec "$(dirname "$0")/.venv/bin/python" -m agent_relay "$@"
