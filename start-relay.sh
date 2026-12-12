#!/usr/bin/env sh
# Start the agent relay (macOS / Linux). Leave this terminal open while agents work.
cd "$(dirname "$0")" || exit 1
exec .venv/bin/python -m agent_relay serve "$@"
