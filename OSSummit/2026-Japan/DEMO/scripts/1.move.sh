#!/usr/bin/env bash
# Live demo 1 RUNNER: does moving the instructions from CLAUDE.md to AGENTS.md change tokens or time?
# Claude Code only, one call at a time, one Enter. The measuring and the screen are in speed.py (mode "move").
# Run ./0.setup_before.sh first: it builds the folders in $DEMO_DIR/speed and warms Claude Code.
set -uo pipefail
HERE_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE_SCRIPTS/common.sh"
for f in 0-empty 1-before 2-after; do
  [ -d "$SPEED_DIR/$f" ] || { echo "✗ $SPEED_DIR/$f is missing. Run ./0.setup_before.sh first." >&2; exit 1; }
done
SPEED_DIR="$SPEED_DIR" CLAUDE_MODEL="$CLAUDE_MODEL" ASK="$ASK" python3 "$HERE_SCRIPTS/speed.py" move
