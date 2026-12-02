#!/usr/bin/env bash
# Run this BEFORE the talk. It checks the tools, starts and warms the local model, rebuilds the demo
# folders, and asks every agent once so the first live answer is not a cold start.
# It also covers a Claude Code rule: the first session right after an update does not read AGENTS.md.
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  BOLD=$'\033[1m'; DIM=$'\033[2m'; RST=$'\033[0m'; GREEN=$'\033[32m'; RED=$'\033[31m'; YEL=$'\033[33m'
else BOLD=; DIM=; RST=; GREEN=; RED=; YEL=; fi
ok()   { printf '  %s✓%s %s\n' "$GREEN" "$RST" "$1"; }
bad()  { printf '  %s✗%s %s\n' "$RED" "$RST" "$1"; }
work() { printf '  %s…%s %s\n' "$YEL" "$RST" "$1"; }
why()  { printf '  %s%s%s\n' "$DIM" "$1" "$RST"; }   # what this step is for
FAIL=0

printf '%s[1/5] tools%s\n' "$BOLD" "$RST"
why "Every program the demo calls is installed. Versions matter: agents change what they read between releases."
for c in claude opencode codex goose ollama python3; do
  if command -v "$c" >/dev/null 2>&1; then ok "$c"; else bad "$c not found"; FAIL=1; fi
done
[ -n "${TO[*]:-}" ] && ok "timeout: ${TO[0]}" || work "no timeout/gtimeout: a hung agent will not be cut off (brew install coreutils)"
printf '  %sclaude %s, opencode %s, %s, goose %s%s\n' "$DIM" "$(claude --version 2>/dev/null | awk '{print $1}')" \
  "$(opencode --version 2>/dev/null)" "$(codex --version 2>/dev/null)" "$(goose --version 2>/dev/null | tr -d ' ')" "$RST"
[ "$FAIL" = 1 ] && { echo "Install the missing tools first." >&2; exit 1; }

printf '%s[2/5] ollama and %s%s\n' "$BOLD" "$LOCAL_MODEL" "$RST"
why "OpenCode, Codex CLI and goose answer with this local model. Loading it now keeps the first live answer fast."
if ! curl -s localhost:11434/api/tags >/dev/null 2>&1; then
  work "ollama is not running. Starting it in the background with $OLLAMA_DEMO_ENV (log: $DEMO_DIR.ollama.log)"
  env $OLLAMA_DEMO_ENV nohup ollama serve > "$DEMO_DIR.ollama.log" 2>&1 &
  for _ in $(seq 1 30); do curl -s localhost:11434/api/tags >/dev/null 2>&1 && break; sleep 1; done
fi
curl -s localhost:11434/api/tags >/dev/null 2>&1 && ok "ollama is up" || { bad "ollama did not start"; exit 1; }
# A server someone else started may lack the settings. Do not stop it on our own: it may be in use. Say how to restart.
SRV_ENV=$(ps eww -o command= -p "$(pgrep -f 'ollama serve' | head -1)" 2>/dev/null)
MISSING=""; for kv in $OLLAMA_DEMO_ENV; do case "$SRV_ENV" in *"$kv"*) ;; *) MISSING="$MISSING $kv" ;; esac; done
if [ -n "$MISSING" ]; then
  bad "ollama is running without:$MISSING"
  echo "    Without them the three local agents queue behind each other and the model unloads after 5 idle minutes."
  echo "    Restart it (quit the Ollama app first if you use it), then run this setup again:"
  echo "      pkill -f 'ollama serve'; $OLLAMA_DEMO_ENV nohup ollama serve > $DEMO_DIR.ollama.log 2>&1 &"
  exit 1
fi
ok "ollama settings: $OLLAMA_DEMO_ENV"
if ! ollama list 2>/dev/null | awk '{print $1}' | grep -qx "$LOCAL_MODEL"; then
  work "pulling $LOCAL_MODEL"; ollama pull "$LOCAL_MODEL" || { bad "pull failed"; exit 1; }
fi
curl -s localhost:11434/api/generate -d "{\"model\":\"$LOCAL_MODEL\",\"prompt\":\"hi\",\"stream\":false,\"keep_alive\":\"3h\"}" >/dev/null \
  && ok "$LOCAL_MODEL loaded and kept warm for 3 hours" || { bad "could not load $LOCAL_MODEL"; exit 1; }

printf '%s[3/5] demo folders in %s%s\n' "$BOLD" "$DEMO_DIR" "$RST"
why "One folder per scene; the demo never changes them. A CLAUDE.md above them would change the answers."
make_folders
ok "1-agents-only/  AGENTS.md (SAKURA)"
ok "2-both/         AGENTS.md (SAKURA) + CLAUDE.md (FUJI)"
ok "3-claude-only/  CLAUDE.md (FUJI)"
ok "4-local/        AGENTS.md (SAKURA) + CLAUDE.local.md (MOMIJI)"
ok "5-import/       AGENTS.md (SAKURA) + CLAUDE.md (@AGENTS.md)"
# Claude Code reads CLAUDE.md files in parent folders too, which would change what the demo shows.
d="$(dirname "$DEMO_DIR")"
while [ "$d" != "/" ]; do
  for f in CLAUDE.md CLAUDE.local.md AGENTS.md; do
    [ -e "$d/$f" ] && { bad "found $d/$f above the demo folder. Set DEMO_DIR somewhere else."; exit 1; }
  done
  d="$(dirname "$d")"
done
ok "no instruction file above $DEMO_DIR"

make_speed_folders
ok "speed/  0-empty, 1-before, 2-after, 3-slim, 4-ja, 5-both, 6-same (for ./1.move.sh, ./2.both.sh and ./3.tokens.sh)"

printf '%s[4/5] warm-up: ask each agent once in 2-both/%s\n' "$BOLD" "$RST"
why "The same question as the demo. The word shows which file was loaded; 0 tool calls means it came in as instructions."
why "This also uses up Claude Code's first session after an update, which does not read AGENTS.md."
for a in claude opencode codex goose; do
  case "$a" in claude) want=FUJI ;; *) want=SAKURA ;; esac
  got=-; tools=0; reply=
  for try in 1 2 3; do
    t0=$(date +%s); read -r got tools reply < <(ask_agent "$a" "$DEMO_DIR/2-both"); t1=$(date +%s)
    [ "$got" != "-" ] && [ "$tools" = 0 ] && break
    work "$a: not a one-word answer ($try/3): ${reply}"
    is_limit "$reply" && break
  done
  if [ "$got" = "$want" ] && [ "$tools" = 0 ]; then ok "$a -> $got ($(word_file "$got")), tool calls 0, $((t1 - t0))s"
  elif is_limit "$reply"; then bad "$a hit a usage limit: ${reply}"; FAIL=1
  else bad "$a -> $got, tool calls $tools (expected $want). Reply: ${reply}"; FAIL=1; fi
done
if [ "$FAIL" != 1 ]; then
  why "Then all four at once, as on stage. The first parallel round reads each agent's long prompt; later rounds reuse it."
  t0=$(date +%s); python3 "$HERE/scripts/race.py" "$DEMO_DIR/1-agents-only" "$DEMO_DIR/.warmup.json" >/dev/null 2>&1; t1=$(date +%s)
  ok "parallel warm-up done ($((t1 - t0))s). Scene 1 will not pay the first-round cost"
fi

printf '%s[5/5] result%s\n' "$BOLD" "$RST"
if [ "$FAIL" = 0 ]; then ok "ready. Run ./1.move.sh (demo 1), ./2.both.sh (demo 2), ./3.tokens.sh (demo 3). Backup: ./8.backup_four_agents.sh"
else bad "not ready. Fix the lines marked ✗, then run this again."; exit 1; fi
