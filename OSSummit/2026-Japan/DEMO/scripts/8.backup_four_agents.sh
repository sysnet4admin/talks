#!/usr/bin/env bash
# BACKUP demo RUNNER for "One .md File for Every AI Agent" (the talk shows its results as a figure). Five scenes, one Enter each. Every scene is a
# folder with a different set of instruction files; on Enter the same question goes to Claude Code,
# OpenCode, Codex CLI and goose AT THE SAME TIME (race.py), with a live elapsed-time view in milliseconds.
# The live times are NOT independent (the three local agents share one model server), so the screen does
# not draw conclusions from them; the repeated, sequential measurement does.
# Banners and lines for the audience are Japanese (Tokyo audience); dim lines are English notes.
#
# Each instruction file holds a different secret word, so the word an agent answers with shows which file
# it loaded. Scene messages are printed only when the results match what the scene is meant to show,
# so the screen never claims something the agents did not do on the day.
# The scene folders are never changed, so a rehearsal can repeat without a reset.
#
# set -e is intentionally OFF: a hiccup in one scene must not abort the live demo.
set -uo pipefail
HERE_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE_SCRIPTS/common.sh"

for s in "${SCENES[@]}"; do
  if [ ! -d "$DEMO_DIR/$s" ]; then
    echo "✗ $DEMO_DIR/$s is missing. Run ./0.setup_before.sh first." >&2
    exit 1
  fi
done

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  BOLD=$'\033[1m'; DIM=$'\033[2m'; RST=$'\033[0m'
  GREEN=$'\033[32m'; YEL=$'\033[33m'; RED=$'\033[31m'; MAG=$'\033[35m'; INV=$'\033[7m'
else
  BOLD=; DIM=; RST=; GREEN=; YEL=; RED=; MAG=; INV=
fi
step()    { printf '\n%s %s %s\n' "${INV}${BOLD}${YEL}" "$1" "${RST}"; }
step_ok() { printf '\n%s %s %s\n' "${INV}${BOLD}${GREEN}" "$1" "${RST}"; }
note()    { printf '  %s%s%s\n' "${DIM}" "$1" "${RST}"; }          # dim English presenter note
say()     { printf '  %s\n' "$1"; }                                # Japanese line for the audience

RES="$DEMO_DIR/.results"; rm -rf "$RES"; mkdir -p "$RES"

# scene <folder> : show the files in the folder, wait for Enter, run the four agents at once.
scene() {
  local dir="$DEMO_DIR/$1" f
  printf '\n  %s$ ls %s%s\n' "${DIM}" "$1" "${RST}"
  for f in $(ls "$dir"); do
    printf '  %s│%s %-16s %s%s%s\n' "${DIM}" "${RST}" "$f" "${DIM}" "$(grep -v '^#' "$dir/$f" | grep -v '^$' | head -1)" "${RST}"
  done
  printf '\n    %s↵ Enter で4つ同時に実行 / press Enter to ask all four at once%s ' "${DIM}" "${RST}"
  IFS= read -r _
  printf '\n'
  python3 "$HERE_SCRIPTS/race.py" "$dir" "$RES/$1.json"
}
# got <scene> <agent> : which file that agent read in that scene ("?" if it had no valid answer)
got() { python3 -c 'import json,sys; print((json.load(open(sys.argv[1])).get(sys.argv[2]) or {}).get("file", "?"))' "$RES/$1.json" "$2" 2>/dev/null || echo "?"; }
# expect <scene> <claude> <opencode> <codex> <goose> : true if the scene came out as intended
expect() { [ "$(got "$1" claude)" = "$2" ] && [ "$(got "$1" opencode)" = "$3" ] && [ "$(got "$1" codex)" = "$4" ] && [ "$(got "$1" goose)" = "$5" ]; }
# other <scene> : the scene did not come out as intended. If an agent had no valid answer, race.py already said so.
other() {
  local a
  for a in claude opencode codex goose; do [ "$(got "$1" "$a")" = "?" ] && return; done
  say "${DIM}想定と違う結果になりました。バージョンによって挙動が変わることがあります。${RST}"
  note "The result is not what this scene expects. Behavior can change between versions."
}

printf '%s=== 予備デモ: 4つのエージェントに同時に質問する / Backup demo: ask four agents at once ===%s\n' "${BOLD}${YEL}" "${RST}"
note "One Enter per scene. OpenCode, Codex CLI and goose run on a local model ($LOCAL_MODEL, ollama). Claude Code uses $CLAUDE_MODEL."

step "[rule] 【ルール】4つのエージェントに、同じ質問を同時に送ります。"
note "The same question goes to all four agents at the same time."
say "質問: プロジェクトの指示にある「秘密の単語」を1語で答えてください。なければ NONE と答えてください。"
say "      ツールは使わず、ファイルも開かないでください。"
note "Q: $ASK"
say "指示ファイルごとに秘密の単語が違うので、答えを見ればどのファイルを読んだかが分かります。"
note "Each instruction file has a different secret word, so the answer shows which file was read."
say "  ${BOLD}${MAG}SAKURA${RST} (桜) = AGENTS.md    ${BOLD}${MAG}FUJI${RST} (富士) = CLAUDE.md    ${BOLD}${MAG}MOMIJI${RST} (紅葉) = CLAUDE.local.md"
say "ツール呼び出しが0回なら、ファイルを開いたのではなく、最初から指示として読み込んでいます。"
note "0 tool calls: the agent did not open the file. The file was given to it as instructions from the start."
note "⟳2/3 on a row: that agent did not reply with one word, so it was asked again (try 2 of 3)."

step "[scene 1] 【シーン1】AGENTS.md だけ"
note "Only AGENTS.md."
scene 1-agents-only
if expect 1-agents-only AGENTS.md AGENTS.md AGENTS.md AGENTS.md; then
  say "${BOLD}4つとも AGENTS.md を読みました。1つのファイルで4つすべてに指示が伝わります。${RST}"
  note "All four read AGENTS.md. One file works for every agent."
else other 1-agents-only; fi
say "${DIM}この時間は毎回ばらつきます。4つ同時に動かすので、互いに影響し合います。速さの比較には使えません。${RST}"
note "Time changes on every run, and the four agents slow each other down. This is not a speed test (see demo 1, ./1.move.sh)."

step "[scene 2] 【シーン2】CLAUDE.md と AGENTS.md の両方"
note "Both CLAUDE.md and AGENTS.md."
scene 2-both
if expect 2-both CLAUDE.md AGENTS.md AGENTS.md AGENTS.md; then
  say "${BOLD}同じフォルダなのに、Claude Code だけ CLAUDE.md を読みました。${RST}"
  note "Same folder, but only Claude Code read CLAUDE.md."
else other 2-both; fi

step "[scene 3] 【シーン3】CLAUDE.md だけ"
note "Only CLAUDE.md."
scene 3-claude-only
if expect 3-claude-only CLAUDE.md CLAUDE.md "(nothing)" "(nothing)"; then
  say "${BOLD}OpenCode は AGENTS.md がないときだけ CLAUDE.md を読みます。Codex CLI と goose は既定では読みません。${RST}"
  note "OpenCode reads CLAUDE.md only when there is no AGENTS.md. Codex CLI and goose do not read it by default."
  note "A NONE row shows no time: no file was loaded, so there is nothing to time."
else other 3-claude-only; fi

step "[scene 4] 【シーン4】AGENTS.md と、個人用の CLAUDE.local.md"
note "AGENTS.md and a personal CLAUDE.local.md (people usually keep it out of git)."
scene 4-local
if expect 4-local CLAUDE.local.md AGENTS.md AGENTS.md AGENTS.md; then
  say "${BOLD}個人用のファイルが1つあるだけで、Claude Code は AGENTS.md を読まなくなりました。エラーも警告も出ません。${RST}"
  note "With one personal file, Claude Code stopped reading AGENTS.md. No error, no warning."
  note "Default setting (claude-md-or-agents-md): any CLAUDE.md or CLAUDE.local.md here or above turns AGENTS.md off."
else other 4-local; fi

step "[fix] 【シーン5 解決策】CLAUDE.md の中身を「@AGENTS.md」の1行にする"
note "The fix: CLAUDE.md has only one line, @AGENTS.md."
scene 5-import
if expect 5-import AGENTS.md AGENTS.md AGENTS.md AGENTS.md; then
  say "${BOLD}4つとも AGENTS.md を読みました。この1行があれば、設定を変えなくても Claude Code は AGENTS.md を読みます。${RST}"
  note "All four read AGENTS.md. With this line, Claude Code reads it without any setting change."
  note "Checked 2026-11-17: with this CLAUDE.md, a CLAUDE.local.md no longer hides AGENTS.md; both load."
else other 5-import; fi

step_ok "[summary] 【まとめ】今回の実行で、4つのエージェントが実際に答えた単語です。"
note "Each cell is the word the agent really answered in this run (green = it read AGENTS.md)."
# The table is built from this run's answers ($RES/<scene>.json), not typed in: each cell is the word the agent
# answered. Green = AGENTS.md was read, yellow = another file, red = nothing was read or no valid answer.
python3 - "$RES" "$([ -n "$RST" ] && echo color)" <<'PY'
import json, os, sys, unicodedata
res, color = sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == "color"
w = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
pad = lambda s, n: s + " " * max(n - w(s), 1)
C = {"SAKURA": "\033[1;32m", "FUJI": "\033[1;33m", "MOMIJI": "\033[1;33m", "NONE": "\033[1;31m", "?": "\033[1;31m"}
paint = lambda word: (C.get(word, "") + word + "\033[0m") if color else word
scenes = [("1", "1-agents-only", "AGENTS.md"), ("2", "2-both", "CLAUDE.md + AGENTS.md"), ("3", "3-claude-only", "CLAUDE.md"),
          ("4", "4-local", "AGENTS.md + CLAUDE.local.md"), ("5", "5-import", "AGENTS.md + CLAUDE.md (@AGENTS.md)")]
agents = [("claude", "Claude Code"), ("opencode", "OpenCode"), ("codex", "Codex CLI"), ("goose", "goose")]
widths = [8, 37, 13, 10, 11, 7]
print()
print("  " + "   ".join(f"{paint(k)} = {v}" for k, v in
      [("SAKURA", "AGENTS.md"), ("FUJI", "CLAUDE.md"), ("MOMIJI", "CLAUDE.local.md"), ("NONE", "読み込みなし")]))
print()
print("  " + "".join(pad(h, n) for h, n in zip(["シーン", "フォルダの中身"] + [n for _, n in agents], widths)).rstrip())
green = []
for num, scene, files in scenes:
    try: d = json.load(open(os.path.join(res, scene + ".json")))
    except Exception: d = {}
    line = "  " + pad(num, widths[0]) + pad(files, widths[1])
    for (a, _), n in zip(agents, widths[2:]):
        word = (d.get(a) or {}).get("word", "?")
        line += paint(word) + pad(word, n)[len(word):]
    print(line.rstrip())
    if all((d.get(a) or {}).get("word") == "SAKURA" for a, _ in agents):
        green.append(num)
print()
if green:   # the reading of the table, computed from this run: which rows are all green
    rows = " と ".join(green)
    dim = (lambda t: "\033[2m" + t + "\033[0m") if color else (lambda t: t)
    if len(green) < len(scenes):
        print(f"  4つのエージェントすべてが AGENTS.md を読んだのは、シーン {rows} だけです。")
        print("  " + dim(f"All four agents read AGENTS.md only in scene{'s' if len(green) > 1 else ''} {' and '.join(green)}."))
    else:
        print("  どのシーンでも、4つのエージェントすべてが AGENTS.md を読みました。")
        print("  " + dim("In every scene, all four agents read AGENTS.md."))
open(os.path.join(res, ".green"), "w").write(" ".join(green))   # bash prints the advice only for the expected rows
PY
# The advice follows from the table only when exactly scenes 1 (AGENTS.md alone) and 5 (the import line) are all green.
if [ "$(cat "$RES/.green" 2>/dev/null)" = "1 5" ]; then
  say "${BOLD}CLAUDE.md は置かないか、中身を「@AGENTS.md」の1行だけにしてください。${RST}"
  note "Remove CLAUDE.md, or make it one line: @AGENTS.md"
  say "${BOLD}この1行があれば、CLAUDE.local.md があっても Claude Code は AGENTS.md を読みます。${RST}"
  note "With that line, Claude Code reads AGENTS.md even when there is a CLAUDE.local.md."
else
  say "${DIM}想定と違う結果になりました。バージョンによって挙動が変わることがあります。${RST}"
  note "The result is not what this demo expects. Behavior can change between versions."
fi

note "The main demos: ./scripts/1.move.sh (does the move change tokens or time), ./scripts/2.both.sh (both files kept), ./scripts/3.tokens.sh (how to use fewer tokens)."
printf '\n%s=== 完了 / done. もう一度 / again: ./8.backup_four_agents.sh (準備のやり直しは不要) ===%s\n' "${BOLD}${GREEN}" "${RST}"
