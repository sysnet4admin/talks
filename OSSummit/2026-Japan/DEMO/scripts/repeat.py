#!/usr/bin/env python3
"""Repeat the demo question many times, one call at a time, to back up what the live demo shows.

usage: repeat.py --reps 30 --out <dir> [--seed 1117]

The live demo asks four agents at once, so its times are not independent: three of the agents share one
local model server. This script asks one agent at a time instead, in a shuffled order inside every
repetition, so no agent or folder always runs first or last. It answers two questions:

  1. Which file does each agent read in each folder, and is that the same every time?
  2. Does the time an agent takes depend on which instruction file it reads?

For question 2 the first folder (AGENTS.md only) is measured twice in every repetition ("A/A").
The two runs are identical, so their difference is pure run-to-run noise. A folder only "costs time"
if its difference from the baseline is clearly larger than that noise.

Nothing is retried and nothing is dropped: a reply that is not one known word is recorded as "-".
Every call is written to <out>/runs.csv as soon as it finishes. The exact common.sh and OpenCode config used
are copied to <out>/scripts/ and <out>/config/ (same layout, so relative paths still work). A usage-limit reply
stops the run, and so does an agent that cannot answer during the warm-up.
"""
import argparse
import csv
import datetime
import os
import random
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTS = ["claude", "opencode", "codex", "goose"]
FILES = {"SAKURA": "AGENTS.md", "FUJI": "CLAUDE.md", "MOMIJI": "CLAUDE.local.md", "NONE": "(nothing)"}
LIMIT = re.compile(r"limit|rate.?limit|quota|429|overloaded|credit", re.I)


def ask(common, agent, folder):
    t0 = time.perf_counter()
    out = subprocess.run(["bash", "-c", 'source "$0"; ask_agent "$1" "$2"', common, agent, folder],
                         capture_output=True, text=True).stdout.strip()
    elapsed = time.perf_counter() - t0
    parts = out.split(" ", 2)
    word = parts[0] if parts and parts[0] else "-"
    tools = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    reply = parts[2] if len(parts) > 2 else ""
    return word, tools, reply, elapsed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=30)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=1117)
    args = ap.parse_args()

    os.makedirs(os.path.join(args.out, "scripts"), exist_ok=True)
    common = os.path.join(args.out, "scripts", "common.sh")
    shutil.copy(os.path.join(HERE, "common.sh"), common)
    shutil.copytree(os.path.join(HERE, "..", "config"), os.path.join(args.out, "config"), dirs_exist_ok=True)
    demo_dir = subprocess.run(["bash", "-c", 'source "$0"; echo "$DEMO_DIR"', common],
                              capture_output=True, text=True).stdout.strip()
    scenes = subprocess.run(["bash", "-c", 'source "$0"; echo "${SCENES[@]}"', common],
                            capture_output=True, text=True).stdout.split()
    for s in scenes:
        if not os.path.isdir(os.path.join(demo_dir, s)):
            sys.exit(f"{demo_dir}/{s} is missing. Run 0.setup_before.sh first.")
    # the first scene twice: "<scene>" and "<scene>#again" read the same folder (the A/A control)
    conditions = scenes + [scenes[0] + "#again"]

    with open(os.path.join(args.out, "meta.txt"), "w") as fh:
        fh.write(f"started {datetime.datetime.now().isoformat(timespec='seconds')}\n")
        fh.write(f"reps {args.reps} seed {args.seed}\nagents {' '.join(AGENTS)}\nconditions {' '.join(conditions)}\n")
        for cmd in (["claude", "--version"], ["opencode", "--version"], ["codex", "--version"],
                    ["goose", "--version"], ["ollama", "--version"]):
            v = subprocess.run(cmd, capture_output=True, text=True)
            fh.write(f"{cmd[0]}: {(v.stdout or v.stderr).strip().splitlines()[-1] if (v.stdout or v.stderr) else '?'}\n")

    # warm-up, not recorded. Stop here if an agent cannot answer at all (login, model, or config problem).
    for a in AGENTS:
        word, tools, reply, _ = ask(common, a, os.path.join(demo_dir, scenes[1]))
        if word == "-":
            word, tools, reply, _ = ask(common, a, os.path.join(demo_dir, scenes[1]))
        if word == "-":
            sys.exit(f"warm-up failed for {a}: {reply}")

    path = os.path.join(args.out, "runs.csv")
    new = not os.path.exists(path)
    rng = random.Random(args.seed)
    with open(path, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["rep", "order", "agent", "condition", "word", "file", "tool_calls", "seconds", "reply"])
        for rep in range(1, args.reps + 1):
            jobs = [(a, c) for a in AGENTS for c in conditions]
            rng.shuffle(jobs)
            for order, (agent, cond) in enumerate(jobs, 1):
                folder = os.path.join(demo_dir, cond.split("#")[0])
                word, tools, reply, sec = ask(common, agent, folder)
                w.writerow([rep, order, agent, cond, word, FILES.get(word, "-"), tools, f"{sec:.3f}", reply[:90]])
                fh.flush()
                if word == "-" and LIMIT.search(reply):
                    print(f"usage limit at rep {rep}: {reply}", flush=True)
                    sys.exit(2)
            print(f"rep {rep}/{args.reps} done {datetime.datetime.now().strftime('%H:%M:%S')}", flush=True)
    with open(os.path.join(args.out, "meta.txt"), "a") as fh:
        fh.write(f"finished {datetime.datetime.now().isoformat(timespec='seconds')}\n")


if __name__ == "__main__":
    main()
