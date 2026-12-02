#!/usr/bin/env python3
"""Summarize a repeat.py run: which file each agent read, and whether time depends on the file.

usage: analyze.py <out dir from repeat.py>

Prints Markdown. Nothing is dropped: replies that were not one known word stay in the counts and in the
times. Times are summarized with the median and the middle half (25th to 75th percentile), not the mean,
so one slow call cannot move the summary much.

The A/A control: the AGENTS.md-only folder is measured twice in every repetition. The difference between
those two runs is noise by construction. For every other folder, the paired difference against the
baseline (the mean of the two A/A runs in the same repetition) is compared with that noise. The interval
is a bootstrap 95% interval of the median difference (2,000 resamples of repetitions, fixed seed).
"""
import csv
import random
import statistics
import sys
from collections import Counter, defaultdict

AGENTS = ["claude", "opencode", "codex", "goose"]
NAMES = {"claude": "Claude Code", "opencode": "OpenCode", "codex": "Codex CLI", "goose": "goose"}


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def boot_median(diffs, n=2000, seed=7):
    rng = random.Random(seed)
    meds = sorted(statistics.median(rng.choices(diffs, k=len(diffs))) for _ in range(n))
    return q(meds, 0.025), q(meds, 0.975)


def main():
    out = sys.argv[1]
    rows = list(csv.DictReader(open(f"{out}/runs.csv")))
    # Only complete repetitions are analyzed. A run stopped by a usage limit leaves its last repetition
    # unfinished; it cannot be paired, so it is left out and reported, not counted.
    per_rep = Counter(r["rep"] for r in rows)
    full = max(per_rep.values())
    partial = sorted(int(k) for k, v in per_rep.items() if v < full)
    rows = [r for r in rows if per_rep[r["rep"]] == full]
    conds = []
    for r in rows:
        if r["condition"] not in conds:
            conds.append(r["condition"])
    again = [c for c in conds if c.endswith("#again")][0]
    base = again.split("#")[0]   # the A/A control measures this folder twice
    folders = [c for c in conds if not c.endswith("#again")]
    folders.sort()
    reps = sorted({int(r["rep"]) for r in rows})
    print(f"# Repeat run: {len(reps)} repetitions, {len(rows)} calls\n")
    if partial:
        print(f"Left out: repetition {', '.join(map(str, partial))} (not finished, for example stopped by a usage limit).\n")

    print("## 1. Which file each agent read\n")
    print("| Folder | " + " | ".join(NAMES[a] for a in AGENTS) + " |")
    print("|---|" + "---|" * len(AGENTS))
    for c in folders + [again]:
        cells = []
        for a in AGENTS:
            rs = [r for r in rows if r["agent"] == a and r["condition"] == c]
            cnt = Counter(r["file"] if int(r["tool_calls"]) == 0 else "used a tool" for r in rs)
            top, k = cnt.most_common(1)[0]
            rest = ", ".join(f"{f} {n}" for f, n in cnt.most_common()[1:])
            cells.append(f"{top} {k}/{len(rs)}" + (f" ({rest})" if rest else ""))
        print(f"| {c} | " + " | ".join(cells) + " |")
    print('\n"-" means the reply was not one known word (a format miss, kept in the counts).\n')

    print("## 2. Seconds per call (median, middle half)\n")
    print("| Folder | " + " | ".join(NAMES[a] for a in AGENTS) + " |")
    print("|---|" + "---|" * len(AGENTS))
    for c in folders + [again]:
        cells = []
        for a in AGENTS:
            xs = [float(r["seconds"]) for r in rows if r["agent"] == a and r["condition"] == c]
            cells.append(f"{statistics.median(xs):.2f} ({q(xs, .25):.2f}-{q(xs, .75):.2f})")
        print(f"| {c} | " + " | ".join(cells) + " |")

    print("\n## 3. Does the file change the time? Paired differences against the baseline\n")
    print(f"Baseline: mean of `{base}` and `{again}` in the same repetition. A/A row: `{again}` minus `{base}`,")
    print("which is noise by construction. Each cell: median difference in seconds [bootstrap 95% interval].\n")
    print("| Folder | " + " | ".join(NAMES[a] for a in AGENTS) + " |")
    print("|---|" + "---|" * len(AGENTS))
    t = defaultdict(dict)
    for r in rows:
        t[(r["agent"], int(r["rep"]))][r["condition"]] = float(r["seconds"])
    for c in [again] + [f for f in folders if f != base]:
        cells = []
        for a in AGENTS:
            diffs = []
            for rep in reps:
                d = t.get((a, rep), {})
                if base in d and again in d and c in d:
                    diffs.append(d[again] - d[base] if c == again else d[c] - (d[base] + d[again]) / 2)
            lo, hi = boot_median(diffs)
            cells.append(f"{statistics.median(diffs):+.2f} [{lo:+.2f}, {hi:+.2f}]")
        label = "A/A (noise)" if c == again else c
        print(f"| {label} | " + " | ".join(cells) + " |")
    print("\nRead a folder as costing time only if its interval stays clear of zero and its median is larger than")
    print("the spread the A/A row shows. Each agent uses its own model, so compare within a column, not across.")


if __name__ == "__main__":
    main()
