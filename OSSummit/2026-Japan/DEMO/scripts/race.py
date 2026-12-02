#!/usr/bin/env python3
"""Ask Claude Code, OpenCode, Codex CLI and goose the same question at the same time, with a live view.

usage: race.py <folder> <results.json>

Each agent is called through ask_agent in common.sh, so there is one place that knows how to call and
read each agent. A row shows the elapsed time to the millisecond while the agent runs, then the secret
word, the file it comes from, and the tool-call count. An answer counts only with zero tool calls.
If the reply is not one known word, that agent is asked again (up to 3 times). A usage-limit reply is
not retried. The word each agent answered and its file are written to <results.json> for the summary table.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.join(HERE, "common.sh")
AGENTS = [("claude", "Claude Code"), ("opencode", "OpenCode"), ("codex", "Codex CLI"), ("goose", "goose")]
FILES = {"SAKURA": "AGENTS.md", "FUJI": "CLAUDE.md", "MOMIJI": "CLAUDE.local.md", "NONE": "(nothing)"}
LIMIT = re.compile(r"limit|rate.?limit|quota|429|overloaded|credit", re.I)

TTY = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
B, D, R, MAG, YEL, RED = ("\033[1m", "\033[2m", "\033[0m", "\033[35m", "\033[33m", "\033[31m") if TTY else ("",) * 6


def ask(agent, folder):
    out = subprocess.run(["bash", "-c", 'source "$0"; ask_agent "$1" "$2"', COMMON, agent, folder],
                         capture_output=True, text=True).stdout.strip()
    parts = out.split(" ", 2)
    word = parts[0] if parts and parts[0] else "-"
    tools = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    reply = parts[2] if len(parts) > 2 else ""
    return word, tools, reply


def main():
    folder, results_path = sys.argv[1], sys.argv[2]
    state = {a: {"status": "run", "attempt": 1, "word": None, "tools": 0, "reply": "", "t": None} for a, _ in AGENTS}
    start = time.perf_counter()

    def worker(agent):
        s = state[agent]
        for attempt in (1, 2, 3):
            s["attempt"] = attempt
            word, tools, reply = ask(agent, folder)
            s["reply"] = reply
            if word == "-" and LIMIT.search(reply):
                s["status"] = "limit"
                break
            if word != "-" and tools == 0:
                s.update(status="done", word=word, tools=tools)
                break
        else:
            s["status"] = "fail"
        s["t"] = time.perf_counter() - start

    def row(agent, name):
        s = state[agent]
        retry = f" ⟳{s['attempt']}/3" if s["attempt"] > 1 else ""
        head = f"  {name:<12} "
        if s["status"] == "run":
            return f"{head}{D}… {time.perf_counter() - start:7.3f}s{retry}{R}"
        if s["status"] == "done":
            f = FILES[s["word"]]
            # Time is dim: one run's time is not a speed comparison (the agents also share one local model
            # server here). For NONE there is no file, so no time is shown at all.
            t = f"{s['t']:7.3f}s" if s["word"] != "NONE" else " " * 8
            return (f"{head}{B}{MAG}{s['word']:<6}{R} → {B}{f:<15}{R} {D}{t}"
                    f"  tool calls {s['tools']}{retry}{R}")
        if s["status"] == "limit":
            return f"{head}{RED}✗ 利用上限 / usage limit: {s['reply'][:60]}{R}"
        return f"{head}{RED}✗ 有効な答えなし / no valid answer: {s['reply'][:60]}{R}"

    threads = [threading.Thread(target=worker, args=(a,)) for a, _ in AGENTS]
    for t in threads:
        t.start()
    if TTY:
        print("\n".join(row(a, n) for a, n in AGENTS), flush=True)
        while any(t.is_alive() for t in threads):
            time.sleep(0.05)
            sys.stdout.write(f"\033[{len(AGENTS)}A" + "".join(f"\033[K{row(a, n)}\n" for a, n in AGENTS))
            sys.stdout.flush()
    for t in threads:
        t.join()
    if TTY:
        sys.stdout.write(f"\033[{len(AGENTS)}A" + "".join(f"\033[K{row(a, n)}\n" for a, n in AGENTS))
    else:
        print("\n".join(row(a, n) for a, n in AGENTS))
    with open(results_path, "w") as fh:
        # word: what the agent actually answered; the summary table shows it, so it is visibly this run's result
        json.dump({a: ({"word": s["word"], "file": FILES[s["word"]]} if s["status"] == "done" else {"word": "?", "file": "?"})
                   for a, s in state.items()}, fh)
    if any(s["status"] == "limit" for s in state.values()):
        print(f"  {RED}✗ 利用上限に達しました。録画に切り替えます / usage limit, switch to the recording{R}")
    elif any(s["status"] == "fail" for s in state.values()):
        print(f"  {RED}✗ 3回とも有効な答えが得られませんでした。録画に切り替えます / switch to the recording{R}")


if __name__ == "__main__":
    main()
