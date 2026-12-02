#!/usr/bin/env bash
# Live demo 2 RUNNER: keep both CLAUDE.md and AGENTS.md. With the default setting one file is skipped;
# with the setting claude-md-and-agents-md (passed as or-to-and.json) two different files are both loaded (about twice the tokens); identical files load once.
# Claude Code only, one call at a time, six Enters (run each scene, then go on). The measuring and the screen are in speed.py (mode "both").
# Run ./0.setup_before.sh first: it builds the folders in $DEMO_DIR/speed and warms Claude Code.
set -uo pipefail
HERE_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE_SCRIPTS/common.sh"
for f in 0-empty 5-both 6-same or-to-and.json; do
  [ -e "$SPEED_DIR/$f" ] || { echo "✗ $SPEED_DIR/$f is missing. Run ./0.setup_before.sh first." >&2; exit 1; }
done
SPEED_DIR="$SPEED_DIR" CLAUDE_MODEL="$CLAUDE_MODEL" ASK="$ASK" ASK_ALL="$ASK_ALL" python3 "$HERE_SCRIPTS/speed.py" both
