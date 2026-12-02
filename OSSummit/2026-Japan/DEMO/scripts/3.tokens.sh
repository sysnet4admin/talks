#!/usr/bin/env bash
# Live demo 3 RUNNER: how to use fewer tokens when you move to AGENTS.md (move the parts needed only sometimes to a skill, and the language).
# Claude Code only, one call at a time, four Enters (run each step, then go on). SKILL_DEMO=1 adds the skill scene. The measuring and the screen are in speed.py (mode "save").
# Run ./0.setup_before.sh first: it builds the folders in $DEMO_DIR/speed and warms Claude Code.
set -uo pipefail
HERE_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE_SCRIPTS/common.sh"
for f in 0-empty 2-after 3-slim 4-ja; do
  [ -d "$SPEED_DIR/$f" ] || { echo "✗ $SPEED_DIR/$f is missing. Run ./0.setup_before.sh first." >&2; exit 1; }
done
SPEED_DIR="$SPEED_DIR" CLAUDE_MODEL="$CLAUDE_MODEL" ASK="$ASK" python3 "$HERE_SCRIPTS/speed.py" save
