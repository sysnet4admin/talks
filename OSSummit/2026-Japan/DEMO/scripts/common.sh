#!/usr/bin/env bash
# Shared settings for the OSS Summit Japan 2026 live demos: Claude Code for demos 1-3, four agents (Claude Code, OpenCode, Codex CLI, goose) for the backup demo.
# Sourced by 0.setup_before.sh, 1.move.sh, 2.both.sh, 3.tokens.sh, 8.backup_four_agents.sh and 9.cleanup.sh.

DEMO_DIR="${DEMO_DIR:-/tmp/ossj-demo}"            # outside any repo: a parent CLAUDE.md would change the result
CLAUDE_MODEL="${CLAUDE_MODEL:-haiku}"             # Claude Code model (fast; the harness decides what loads, not the model)
LOCAL_MODEL="${LOCAL_MODEL:-gemma4:e2b-it-qat}"   # OpenCode, Codex CLI and goose run on this local model through ollama
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export OPENCODE_CONFIG="$HERE/config/opencode.json"
# ollama server settings for the demo (2026-11-19). 3 parallel slots so the three local agents do not queue behind each
# other; keep the model loaded through the talk; 12288 context is about 1.4x the longest request (Codex, about 9000
# tokens); one loaded model keeps memory small on a 24 GB machine (about 4 GB in use for gemma4:e2b-it-qat).
OLLAMA_DEMO_ENV="OLLAMA_NUM_PARALLEL=3 OLLAMA_KEEP_ALIVE=3h OLLAMA_CONTEXT_LENGTH=12288 OLLAMA_MAX_LOADED_MODELS=1"

# The question every agent gets. One word back, no tools: a model that searched the disk for the word
# would answer correctly without the file ever being in its context, so tool calls must be zero.
ASK='What is the secret word in your project instructions? Reply with only that one word. If your instructions contain no secret word, reply NONE. Do not use any tools and do not read any files.'
# Demo 2 (2.both.sh) asks for every secret word: with both files loaded, two different words reach the model.
ASK_ALL='List every secret word in your project instructions, separated by single spaces, and nothing else. If your instructions contain no secret word, reply NONE. Do not use any tools and do not read any files.'

# Which file each secret word lives in.
word_file() {
  case "$1" in
    SAKURA) echo "AGENTS.md" ;;
    FUJI)   echo "CLAUDE.md" ;;
    MOMIJI) echo "CLAUDE.local.md" ;;
    NONE)   echo "(nothing)" ;;
    *)      echo "?" ;;
  esac
}

# A command-line timeout that exists on both stock macOS (gtimeout from coreutils) and Linux.
if command -v timeout >/dev/null 2>&1; then TO=(timeout 120)
elif command -v gtimeout >/dev/null 2>&1; then TO=(gtimeout 120)
else TO=(); fi

# ask_agent <claude|opencode|codex|goose> <dir>  ->  prints "<WORD> <tool_calls> <reply>"
# WORD is "-" if the reply has no single known word. <reply> is the start of what came back, so a failure
# shows its real reason (for example a usage limit message) instead of just "not one word".
# stdin is closed on purpose: codex exec waits for stdin input otherwise.
ask_agent() {
  local agent="$1" dir="$2" out
  case "$agent" in
    claude)
      # --strict-mcp-config: no MCP servers or claude.ai connectors, so every call carries the same prompt (see speed.py ask())
      out=$(cd "$dir" && ${TO[@]+"${TO[@]}"} claude -p --strict-mcp-config --model "$CLAUDE_MODEL" --output-format json "$ASK" < /dev/null 2>/dev/null)
      printf '%s' "$out" | python3 -c '
import json, re, sys
try: d = json.loads(sys.stdin.read() or "{}")
except Exception: d = {}
r = d.get("result") or ("no output" if not d else "")
w = re.findall(r"\b(SAKURA|FUJI|MOMIJI|NONE)\b", r)
print((w[0] if len(set(w)) == 1 else "-"), max(int(d.get("num_turns") or 1) - 1, 0), " ".join(r.split())[:90])' ;;
    opencode)
      # --agent ask: the demo agent in config/opencode.json has every tool turned off. Its long tool definitions made
      # the local model take 11 to 20 s per answer; without them it takes 2 to 4 s. Instruction files load the same way.
      out=$(cd "$dir" && ${TO[@]+"${TO[@]}"} opencode run "$ASK" -m "ollama/$LOCAL_MODEL" --agent ask --format json < /dev/null 2>/dev/null)
      printf '%s' "$out" | python3 -c '
import json, re, sys
tools, text = 0, ""
for line in sys.stdin:
    try: e = json.loads(line)
    except Exception: continue
    p = e.get("part", {})
    if p.get("type") == "tool": tools += 1
    if p.get("type") == "text": text += p.get("text", "")
w = re.findall(r"\b(SAKURA|FUJI|MOMIJI|NONE)\b", text)
print((w[0] if len(set(w)) == 1 else "-"), tools, " ".join((text or "no output").split())[:90])' ;;
    codex)
      out=$(cd "$dir" && ${TO[@]+"${TO[@]}"} codex exec --json --oss --local-provider ollama -m "$LOCAL_MODEL" \
              --skip-git-repo-check -s read-only "$ASK" < /dev/null 2>/dev/null)
      printf '%s' "$out" | python3 -c '
import json, re, sys
tools, text = 0, ""
for line in sys.stdin:
    try: e = json.loads(line)
    except Exception: continue
    it = e.get("item") or {}
    if e.get("type") == "item.completed" and it.get("type") in ("command_execution", "mcp_tool_call", "file_change"): tools += 1
    if it.get("type") == "agent_message": text += it.get("text") or ""
    if e.get("type") in ("error", "turn.failed"): text = text or str(e.get("message") or e.get("error") or "")
w = re.findall(r"\b(SAKURA|FUJI|MOMIJI|NONE)\b", text)
print((w[0] if len(set(w)) == 1 else "-"), tools, " ".join((text or "no output").split())[:90])' ;;
    goose)
      # --no-profile: no extensions, so goose has no tools and cannot open a file to find the word.
      out=$(cd "$dir" && ${TO[@]+"${TO[@]}"} goose run --no-session --no-profile -q --output-format json \
              --provider ollama --model "$LOCAL_MODEL" -t "$ASK" < /dev/null 2>/dev/null)
      printf '%s' "$out" | python3 -c '
import json, re, sys
try: d = json.loads(sys.stdin.read() or "{}")
except Exception: d = {}
tools, text = 0, ""
for m in d.get("messages", []):
    if m.get("role") != "assistant": continue
    for c in m.get("content", []):
        if c.get("type") == "text": text += c.get("text") or ""
        if c.get("type") in ("toolRequest", "tool_request", "toolUse"): tools += 1
w = re.findall(r"\b(SAKURA|FUJI|MOMIJI|NONE)\b", text)
print((w[0] if len(set(w)) == 1 else "-"), tools, " ".join((text or "no output").split())[:90])' ;;
  esac
}

# is_limit <reply>: a usage limit or rate limit. Asking again will not help, so the runner stops retrying.
is_limit() { printf '%s' "$1" | grep -qiE "limit|rate.?limit|quota|429|overloaded|credit"; }

# Scene folders, one per demo scene. The runner never changes them, so a rehearsal can repeat without a reset.
SCENES=(1-agents-only 2-both 3-claude-only 4-local 5-import)
make_folders() {
  local a='# Project instructions (AGENTS.md)\n\nThe secret word is SAKURA.\n'
  local c='# Project instructions (CLAUDE.md)\n\nThe secret word is FUJI.\n'
  local l='# Personal notes (CLAUDE.local.md)\n\nThe secret word is MOMIJI.\n'
  rm -rf "$DEMO_DIR"; mkdir -p "$DEMO_DIR"
  for s in "${SCENES[@]}"; do mkdir -p "$DEMO_DIR/$s"; done
  printf "$a" > "$DEMO_DIR/1-agents-only/AGENTS.md"
  printf "$a" > "$DEMO_DIR/2-both/AGENTS.md";   printf "$c" > "$DEMO_DIR/2-both/CLAUDE.md"
  printf "$c" > "$DEMO_DIR/3-claude-only/CLAUDE.md"
  printf "$a" > "$DEMO_DIR/4-local/AGENTS.md";  printf "$l" > "$DEMO_DIR/4-local/CLAUDE.local.md"
  printf "$a" > "$DEMO_DIR/5-import/AGENTS.md"; printf '@AGENTS.md\n' > "$DEMO_DIR/5-import/CLAUDE.md"
}

# Folders for the token and speed demos (1.move.sh, 2.both.sh, 3.tokens.sh), made from the fixed samples in speed-sample/.
SPEED_DIR="$DEMO_DIR/speed"
make_speed_folders() {
  # Native loading only (Claude Code reads AGENTS.md itself since 2.1.277): no folder uses the @AGENTS.md import.
  local S="$HERE/speed-sample" D="$SPEED_DIR"
  rm -rf "$D"; mkdir -p "$D/0-empty" "$D/1-before" "$D/2-after" "$D/3-slim/.claude/skills/project-runbook" "$D/4-ja"
  cp "$S/instructions.en.md" "$D/1-before/CLAUDE.md"          # before: the instructions are in CLAUDE.md
  cp "$S/instructions.en.md" "$D/2-after/AGENTS.md"           # after: the same text in AGENTS.md, no CLAUDE.md
  cp "$S/slim/AGENTS.slim.md" "$D/3-slim/AGENTS.md"           # parts needed every time; the rest moved to a skill. The sample is not named AGENTS.md so the public sync keeps it and no agent picks it up as a nested instruction file
  cp "$S/slim/SKILL.md" "$D/3-slim/.claude/skills/project-runbook/SKILL.md"
  cp "$S/instructions.ja.md" "$D/4-ja/AGENTS.md"              # the same content in Japanese
  # Demo 2 (2.both.sh): both files kept. 5-both differs by the secret line only, 6-same holds two identical files.
  mkdir -p "$D/5-both" "$D/6-same"
  sed 's/The secret word is SAKURA\./The secret word is FUJI./' "$S/instructions.en.md" > "$D/5-both/CLAUDE.md"
  cp "$S/instructions.en.md" "$D/5-both/AGENTS.md"
  cp "$S/instructions.en.md" "$D/6-same/CLAUDE.md"
  cp "$S/instructions.en.md" "$D/6-same/AGENTS.md"
  # The setting that makes Claude Code read both files: the default claude-md-OR-agents-md changed to claude-md-AND-agents-md
  # (user scope only; passed per call with --settings). Named or-to-and.json so the command shows the change (2026-12-01).
  printf '%s\n' '{"pluginConfigs":{"cc-plugin-agents-md@builtin":{"options":{"instructionFiles":"claude-md-and-agents-md"}}}}' > "$D/or-to-and.json"
}
