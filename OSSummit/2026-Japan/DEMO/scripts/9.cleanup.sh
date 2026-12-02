#!/usr/bin/env bash
# Remove the demo folders. ollama keeps running; stop it yourself if you started it only for the demo.
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"
rm -rf "$DEMO_DIR"
echo "removed $DEMO_DIR. Next rehearsal: ./0.setup_before.sh"
