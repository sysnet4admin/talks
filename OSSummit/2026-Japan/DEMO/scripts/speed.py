#!/usr/bin/env python3
"""Live demos 1, 2 and 3: the token cost of AGENTS.md, measured on stage.

usage: speed.py move   live demo 1 (1.move.sh): CLAUDE.md only vs AGENTS.md only. Does the move change tokens or time?
       speed.py both   live demo 2 (2.both.sh): keep both CLAUDE.md and AGENTS.md. One is skipped, or both are read
       speed.py save   live demo 3 (3.tokens.sh): how to use fewer tokens when you move (a skill, the language)
The wrappers set SPEED_DIR, CLAUDE_MODEL and ASK.

Claude Code only, one call at a time. Input tokens come from the API usage report, so they are exact and
the same on every run; time is wall time and varies. An empty folder is measured first: its tokens are
Claude Code's own prompt, so "tokens - empty" is what the instruction files add.
Lines for the audience are Japanese; dim lines are English presenter notes. Every number on the screen,
including the closing summary, comes from this run. Messages print only when the results match.
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import threading
import time
import unicodedata

D = os.environ["SPEED_DIR"]
MODEL = os.environ.get("CLAUDE_MODEL", "haiku")
ASK = os.environ["ASK"]
ROUNDS = int(os.environ.get("SPEED_ROUNDS", "5"))
TTY = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
B, DIM, R, Y, G, RED, INV, MAG, ORG, CY = (("\033[1m", "\033[2m", "\033[0m", "\033[33m", "\033[32m", "\033[31m", "\033[7m", "\033[35m",
                                            "\033[38;5;208m", "\033[36m") if TTY else ("",) * 10)
LIMIT = re.compile(r"limit|rate.?limit|quota|429|overloaded|credit", re.I)
PAUSE = float(os.environ.get("SPEED_PAUSE", "1.5"))   # seconds to read a result before the next lines appear


def w(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def pad(s, n):
    return s + " " * max(n - w(s), 1)


def step(t, color=Y):
    print(f"\n{INV}{B}{color} {t} {R}")


def beat():   # a short stop after a result, so the explanation does not follow it at once
    time.sleep(PAUSE)


def say(t):
    print(f"  {t}")


def note(t):
    print(f"  {DIM}{t}{R}")


NEXT = "↵ Enter で次へ / press Enter for the next step"   # explain the result, then move on to the next scene


def enter(t="↵ Enter で実行 / press Enter to run"):
    print(f"\n    {DIM}{t}{R} ", end="", flush=True)
    try:
        input()
    except EOFError:
        print()
    print()


def in_dir(folder):
    """Run in the folder the way a shell `cd` does: cwd and PWD both point there. With cwd alone PWD still names the
    scripts folder, Claude Code builds a slightly different prompt (32 tokens), and haiku then often missed the
    Japanese secret word in 4-ja (3 of 4 NONE, rehearsal 2026-12-04). With PWD set it answered SAKURA every time."""
    p = os.path.join(D, folder)
    return {"cwd": p, "env": dict(os.environ, PWD=p)}


def ask(folder):
    t0 = time.perf_counter()
    # --strict-mcp-config: no MCP servers or claude.ai connectors. A connector that connects late drops about 2,000 tokens
    # from one call and not the next (seen in a rehearsal, 2026-12-04), so the empty-folder baseline would not hold.
    r = subprocess.run(["claude", "-p", "--strict-mcp-config", "--model", MODEL, "--output-format", "json", ASK],
                       **in_dir(folder), stdin=subprocess.DEVNULL, capture_output=True, text=True)
    sec = time.perf_counter() - t0
    try:
        d = json.loads(r.stdout)
        u = d.get("usage", {})
        tok = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        reply = (d.get("result") or "").strip()
    except Exception:
        tok, reply = 0, (r.stdout or r.stderr or "no output").strip()
    words = re.findall(r"\b(SAKURA|NONE)\b", reply)
    word = words[0] if len(set(words)) == 1 else "-"
    if word == "-" and LIMIT.search(reply):
        print(f"\n  {RED}✗ 利用上限に達しました。録画に切り替えます / usage limit: {reply[:80]}{R}")
        sys.exit(2)
    return word, tok, sec, reply


CAT = ("ε=ε=┌(=^･ω･^=)┘", "ε=ε=└(=^･ω･^=)┐")   # two poses of the same width, swapped to look like running
TRACK = 24   # columns the cat runs across before it starts again


def wait(fn, head):
    """Run fn in a thread. Until it returns, a cat runs along the line after `head`; then the line is cleared."""
    box, t0, i = {}, time.perf_counter(), 0
    # keep the line inside the terminal: a wrapped line cannot be redrawn with \r (big projector fonts)
    room = shutil.get_terminal_size().columns - w(re.sub(r"\033\[[0-9;]*m", "", head)) - len("測定中  0.00s  ") - 3 - w(CAT[0]) - 1
    track = max(1, min(TRACK, room))
    th = threading.Thread(target=lambda: box.update(r=fn()))
    th.start()
    while th.is_alive():
        if TTY:
            sys.stdout.write(f"\r\033[K{head}{DIM}測定中 {time.perf_counter() - t0:5.2f}s{R}  {' ' * (i % track)}{CAT[i // 2 % 2]}")
            sys.stdout.flush()
        i += 1
        time.sleep(0.1)
    th.join()
    if TTY:
        sys.stdout.write("\r\033[K"); sys.stdout.flush()
    return box["r"]


def grow(prefix, parts, suffix="", delay=0.02):
    """Draw a bar block by block on one line, then the suffix so it looks like it is being worked out.
    parts = [(color, char, count), ...]. Without a terminal it prints the finished line at once."""
    done = ""
    if TTY:
        for col, ch, n in parts:
            for k in range(1, n + 1):
                sys.stdout.write(f"\r\033[K{prefix}{done}{col}{ch * k}{R}")
                sys.stdout.flush()
                time.sleep(delay)
            done += f"{col}{ch * n}{R}"
        sys.stdout.write(f"\r\033[K")
    else:
        done = "".join(f"{col}{ch * n}{R}" for col, ch, n in parts)
    print(f"{prefix}{done}{suffix}")


def check(word, want, reply):
    return "" if word == want else f"  {RED}✗ expected {want}: {reply[:60]}{R}"


def intro(time_too):
    """The rule and the empty-folder control, shared by both demos. Returns the control median and the 3 values."""
    what = "入力トークン数と時間" if time_too else "入力トークン数"
    step(f"[rule] 【ルール】Claude Code に同じ質問を1つずつ順番に送り、{what}を測ります。")
    note("Claude Code gets the same question, one call at a time. Input tokens" + (" and time are" if time_too else " are") + " measured.")
    say("空のフォルダとの差が、指示ファイル分のトークンです。")
    note("Tokens minus the empty folder = tokens used by the instruction files.")
    say("指示ファイルは実際のプロジェクトと同じくらいの大きさ(約 9 KB、英語)です。")
    note("The instruction file is about 9 KB of English, like a real project.")

    step("[control] 【対照】空のフォルダ (3回の中央値)")
    note("Control: an empty folder, measured 3 times (the median is used).")
    # Measured 3 times and the median is used: once a single control call came out about 700 tokens low.
    calls = [wait(lambda: ask("0-empty"), f"  {pad('空のフォルダ', 34)}{DIM}{k}/3{R} ") for k in (1, 2, 3)]
    bases = [c[1] for c in calls]
    base = statistics.median(bases)
    word = calls[0][0]
    errs = "".join(check(c[0], "NONE", c[3]) for c in calls)
    print(f"  {pad('空のフォルダ', 34)}{B}{MAG}{word:<7}{R}{base:>8,.0f} トークン  {DIM}(3回: {' / '.join(f'{b:,}' for b in bases)}){R}{errs}")
    say("これは Claude Code 自体のプロンプト(システムプロンプト、ツール定義、ユーザー単位の指示)です。")
    note("This is Claude Code's own prompt (system prompt, tool definitions, user-level instructions).")
    say("どのフォルダでも同じです。")
    note("It is the same in every folder.")
    return base, bases


def varied(base, bases):
    if max(bases) - min(bases) > 50:
        note(f"The empty-folder baseline varied ({' / '.join(f'{b:,}' for b in bases)}); the median {base:,.0f} is used")


def demo_move():
    """Live demo 1: the same instructions in CLAUDE.md only, then in AGENTS.md only."""
    print(f"{B}{Y}=== ライブデモ 1: CLAUDE.md の指示を AGENTS.md に移すと、トークンと時間は変わるか ==={R}")
    note(f"Live demo 1: does moving CLAUDE.md to AGENTS.md change tokens or time? Claude Code only ({MODEL}), one call at a time.")
    base, bases = intro(time_too=True)

    step("[before/after] 【移す前と後】同じ指示を、置き場所だけ変えて比べます")
    note("Same instructions, in a different file.")
    say(f"{pad('前 (before)', 14)}CLAUDE.md に指示が全部ある")
    note(f"{pad('', 12)}All instructions are in CLAUDE.md.")
    say(f"{pad('後 (after)', 14)}AGENTS.md に同じ指示がある (CLAUDE.md はなし)")
    note(f"{pad('', 12)}Same instructions in AGENTS.md. There is no CLAUDE.md; Claude Code reads AGENTS.md itself.")
    enter(f"↵ Enter で{ROUNDS}回ずつ交互に実行 / press Enter to run {ROUNDS} rounds, alternating")
    res = {"1-before": [], "2-after": []}
    ok = True
    L, CW = 8, 33   # label column, width of the before and after columns
    def cell(word, tok, sec):   # colored cell, padded by its plain display width
        plain = f"{word:<7}{tok:>6,.0f} トークン  {sec:5.2f}s"
        return f"{B}{MAG}{word:<7}{R}{tok:>6,.0f} トークン  {DIM}{sec:5.2f}s{R}" + " " * max(CW - w(plain), 1)
    def diff(dt, ds):   # tokens plain; time: the sign is green (+) or yellow (-), the number is always orange
        t = f"{ds:+.2f}"
        sc = G if t[0] == "+" else Y
        return f"{B}{dt:+,.0f}{R} トークン  {B}{sc}{t[0]}{R}{ORG}{t[1:]}s{R}"
    bar = f"{DIM}│{R} "
    print(f"  {pad('', L)}{pad('前 (before)  CLAUDE.md', CW)}{bar}{pad('後 (after)  AGENTS.md', CW)}{bar}差 (後 − 前)")
    def running(t0):   # a cell that is still measuring: a ticking timer, padded like a result cell
        txt = f"… {time.perf_counter() - t0:5.2f}s"
        return f"{DIM}{txt}{R}" + " " * max(CW - w(txt), 1)
    blank = " " * CW
    for rnd in range(1, ROUNDS + 1):
        order = ["1-before", "2-after"] if rnd % 2 else ["2-after", "1-before"]   # alternate so neither always goes first
        got, cells = {}, {"1-before": blank, "2-after": blank}
        def row(dcell=""):
            return f"  {pad(f'{rnd}回目', L)}{cells['1-before']}{bar}{cells['2-after']}{bar}{dcell}"
        for f in order:
            box, t0 = {}, time.perf_counter()
            th = threading.Thread(target=lambda: box.update(r=ask(f)))
            th.start()
            while th.is_alive():   # live view: the cell being measured counts up, the other stays as it is
                if TTY:
                    cells[f] = running(t0)
                    sys.stdout.write("\r\033[K" + row()); sys.stdout.flush()
                time.sleep(0.05)
            th.join()
            word, tok, sec, reply = box["r"]
            res[f].append((tok - base, sec))
            ok = ok and word == "SAKURA"
            got[f] = (word, tok - base, sec, check(word, "SAKURA", reply))
            cells[f] = cell(word, tok - base, sec)
        lw, lt, ls, le = got["1-before"]; rw, rt, rs, re_ = got["2-after"]
        final = row(diff(rt - lt, rs - ls)) + le + re_
        sys.stdout.write(("\r\033[K" if TTY else "") + final + "\n"); sys.stdout.flush()
        time.sleep(PAUSE)   # also before the median row
    bt = [t for t, _ in res["1-before"]]; at = [t for t, _ in res["2-after"]]
    bs = [s for _, s in res["1-before"]]; as_ = [s for _, s in res["2-after"]]
    tb, ta = statistics.median(bt), statistics.median(at)
    mb, ma = statistics.median(bs), statistics.median(as_)
    pct = (ta - tb) / tb * 100
    def mcell(tok, sec):
        plain = f"{'':7}{tok:>6,.0f} トークン  {sec:5.2f}s"
        return f"{'':7}{B}{tok:>6,.0f}{R} トークン  {sec:5.2f}s" + " " * max(CW - w(plain), 1)
    print(f"  {pad('中央値', L)}{mcell(tb, mb)}{bar}{mcell(ta, ma)}{bar}{diff(ta - tb, ma - mb)}")
    note("Order alternates each round. Tokens: the same difference every round. Time: up and down.")
    beat()
    if tb - ta == 1:   # checked 2026-11-19: the header before the content names the file; CLAUDE is 1 token more than AGENTS
        say("内容の前に付くヘッダーのファイル名で、CLAUDE は AGENTS より 1 トークン多くなります。")
        note("The 1-token gap is the file name in the header added before the file content: CLAUDE takes 1 more token than AGENTS.")
    print()
    beat()
    # The claim rests on tokens, which are exact. Time is reported honestly but does not decide the conclusion:
    # with 5 runs each, a gap can appear by chance, and which side is faster flips between runs.
    moved_free = ok and abs(pct) < 3
    overlap = min(max(bs), max(as_)) >= max(min(bs), min(as_))
    small_gap = overlap or abs(ma - mb) / min(ma, mb) < 0.25
    if moved_free:
        n = abs(ta - tb)
        ja = "同じ" if n == 0 else f"後が {n:,.0f} トークン{'少ない' if ta < tb else '多い'}"
        en = "the same" if n == 0 else f"after uses {n:,.0f} token{'s' if n != 1 else ''} {'fewer' if ta < tb else 'more'}"
        say(f"{B}AGENTS.md に移しても、入力トークン数はほぼ同じです ({ja})。{R}")
        note(f"Moving to AGENTS.md keeps the input tokens almost the same ({en}).")
    else:
        say(f"{DIM}想定と違う結果になりました。{R}")
        note("The result is not what this demo expects.")
    if small_gap:
        say("時間にも大きな差はありません。実行のたびにばらつきます。")
        note("No big difference in time either. Time changes on every run.")
    else:
        say("今回は時間に差が出ましたが、実行のたびにばらつきます。")
        note("This run shows a time difference, but time changes on every run.")

    varied(base, bases)

    beat()
    if moved_free:   # print the conclusion only when this run supports it
        step("[summary] 【まとめ】AGENTS.md に移すこと自体のコストは、ほぼゼロです。", G)
        note("Moving to AGENTS.md costs almost nothing.")
    else:
        step("[summary] 【まとめ】", G)
        say(f"{DIM}想定と違う結果になりました。{R}")
        note("The result is not what this demo expects.")
    print(f"\n{B}{G}=== 完了 / done. もう一度 / again: ./1.move.sh   次 / next: ./2.both.sh ==={R}")


def demo_save():
    """Live demo 3: start from the English AGENTS.md and change one thing at a time."""
    print(f"{B}{Y}=== ライブデモ 3: AGENTS.md に移すとき、トークンを減らすには ==={R}")
    note(f"Live demo 3: how to use fewer tokens when you move to AGENTS.md. Claude Code only ({MODEL}), one call at a time.")
    base, bases = intro(time_too=False)
    ok = True
    known = {}   # the English AGENTS.md is measured once and is the "before" of both changes

    # One change at a time. Show what changed (files and bytes), measure, then say why the number moved.
    def size(*parts):
        return os.path.getsize(os.path.join(D, *parts))
    def measure(f, before, after):   # both sides measured now, with the cat; the English AGENTS.md only once
        nonlocal ok
        say(f"{DIM}指示ファイル分のトークン{R}")
        note("Instruction tokens (tokens minus the empty folder).")
        if "ta" not in known:
            word, tok, sec, reply = wait(lambda: ask("2-after"), f"  {pad('変更前', 8)}{pad(before, 22)}")
            known["ta"] = tok - base
            ok = ok and word == "SAKURA"
            if word != "SAKURA":
                say(check(word, "SAKURA", reply))
        ta = known["ta"]
        say(f"{pad('変更前', 8)}{pad(before, 22)}{ta:>7,.0f} トークン")
        word, tok, sec, reply = wait(lambda: ask(f), f"  {pad('変更後', 8)}{pad(after, 22)}")
        t = tok - base
        p = (t - ta) / ta * 100
        color = RED if p > 3 else (G if p < -3 else "")
        say(f"{pad('変更後', 8)}{pad(after, 22)}{t:>7,.0f} トークン   {color}{B}{t - ta:+,.0f} トークン ({p:+.0f}%){R}"
            + check(word, "SAKURA", reply))
        known[f] = t
        return p, word == "SAKURA"

    def heads(*parts):   # level-1 and level-2 headings of a markdown file, skipping fenced code
        out, fence = [], False
        for line in open(os.path.join(D, *parts), encoding="utf-8"):
            if line.startswith("```"):
                fence = not fence
            elif not fence and re.match(r"#{1,2} ", line):
                out.append(line.lstrip("#").strip())
        return out
    def sections():   # which sections go into every request, before and after; rows are the headings of the real files
        kept, moved = heads("3-slim", "AGENTS.md"), heads("3-slim", ".claude", "skills", "project-runbook", "SKILL.md")
        on, off, lw = f"{CY}●{R}", f"{Y}○{R}", 40
        def row(label, a, b, color=""):
            print(f"    {color}{pad(label, lw)}{R}{a or ' '}        {b}")
        say(f"{on} 毎回の入力に含まれる   {off} Skill を開いたときだけ含まれる")
        note("Rows are the sections of the file. ● goes into every request; ○ only when the skill is opened.")
        say(f"{' ' * (lw + 2)}{B}変更前   変更後{R}")
        say(f"{B}毎回必要な部分{R} {DIM}(AGENTS.md に残す){R}")
        for h in kept:
            row(h + (" (秘密の単語)" if h == "Project instructions" else ""), on, on)
        say(f"{B}{Y}ときどき必要な部分{R} {DIM}(SKILL.md に移す){R}")
        for h in moved:
            row(h, on, off, Y)
        say(f"{B}{G}変更後に増えるもの{R}")
        row("Skill の名前と説明 (1行)", "", on)
        row("Skill への案内 (AGENTS.md に1行)", "", on)
        # The key picture of demo 3: one file before (AS-IS, left) splits into two after (TO-BE, right).
        print()
        say(f"{B}ファイルの大きさ{R}")
        note("File sizes")
        WL = 30
        left = f"{CY}{B}AGENTS.md{R}  {en_bytes:,} バイト (毎回)"
        say(f"{B}{pad('変更前 (AS-IS)', WL)}{R}       {B}変更後 (TO-BE){R}")
        # The left file and the upper branch share a line; each branch has the color of the file it leads to.
        import unicodedata
        plain = f"AGENTS.md  {en_bytes:,} バイト (毎回)"
        lw_ = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in plain)
        gap = " " * max(1, WL - lw_)
        say(f"{left}{CY}{B}{gap}──┬─→{R} {CY}{B}AGENTS.md{R}  {slim_bytes:>6,} バイト   {B}毎回含まれる{R}")
        say(f"{pad('', WL)}{gap}  {G}{B}└─→{R} {G}{B}SKILL.md {R}  {skill_bytes:>6,} バイト   "
            f"{G}{B}Skill を開いたときだけ{R}")
        note(f"Before: AGENTS.md {en_bytes:,} bytes, in every request. After it splits into two:")
        note(f"AGENTS.md {slim_bytes:,} bytes in every request, SKILL.md {skill_bytes:,} bytes only when the skill is opened.")

    def sizes(f):   # bytes of each section: its heading line and body, up to the next heading (fenced code is not a heading)
        out, fence = [], False
        for line in open(os.path.join(D, f, "AGENTS.md"), encoding="utf-8"):
            if line.startswith("```"):
                fence = not fence
            elif not fence and re.match(r"#{1,2} ", line):
                out.append([line.lstrip("#").strip(), 0])
            if out:
                out[-1][1] += len(line.encode())
        return out
    def growth():   # each section in English and in Japanese: cyan is the English size, yellow is what Japanese adds
        en_s, ja_s = sizes("2-after"), sizes("4-ja")
        if len(en_s) != len(ja_s):   # the Japanese file must have the same sections in the same order
            say(f"{pad('変更前', 8)}{pad('AGENTS.md (英語)', 22)}{en_bytes:>7,} バイト")
            say(f"{pad('変更後', 8)}{pad('AGENTS.md (日本語)', 22)}{ja_bytes:>7,} バイト")
            return
        label = lambda h: h + (" (秘密の単語)" if h == "Project instructions" else "")
        lw, bw = max(w(label(h)) for h, _ in en_s) + 3, 24
        per = max(b for _, b in ja_s) / bw
        say(f"{CY}███{R} 英語   {Y}▒▒▒{R} 日本語で増えた分 (バイト)")
        note("Each row is a section of AGENTS.md, in bytes. Cyan: the English size. Yellow: what Japanese adds.")
        say(f"{' ' * (lw + bw + 4)}{B}  英語   日本語{R}")
        for (h, a), (_, b) in zip(en_s, ja_s):
            ca = max(1, round(a / per))   # a small section still shows one block
            cb = max(round(b / per), ca)
            grow(f"    {pad(label(h), lw)}", [(CY, "█", ca), (Y, "▒", cb - ca)],
                 " " * (bw - cb + 2) + f"{a:>6,} → {b:>6,}  {DIM}×{b / a:.1f}{R}")
        print(f"    {B}{pad('合計 (AGENTS.md)', lw)}{R}{' ' * (bw + 2)}{B}{en_bytes:>6,} → {ja_bytes:>6,}  ×{ja_bytes / en_bytes:.1f}{R}")
        low = min(zip(en_s, ja_s), key=lambda p: p[1][1] / p[0][1])
        if low[0][0] == "Run" and low[1][1] / low[0][1] < 1.15:   # checked 2026-11-19: Run is mostly a block of commands
            say("文章が多いセクションほど増え方が大きく、コマンドが中心の Run はほとんど変わりません。")
            note("Sections with more prose grow more. Run is mostly commands, so it hardly changes.")

    en_bytes, slim_bytes = size("2-after", "AGENTS.md"), size("3-slim", "AGENTS.md")
    skill_bytes, ja_bytes = size("3-slim", ".claude", "skills", "project-runbook", "SKILL.md"), size("4-ja", "AGENTS.md")

    step("[cost 1] 【中身を変える 1】AGENTS.md を分ける: 毎回必要な部分と、ときどき必要な部分")
    note("Change 1: split AGENTS.md. Keep what every request needs. Move what is needed only sometimes into a skill.")
    sections()
    enter()
    slim, good = measure("3-slim", "AGENTS.md だけ", "AGENTS.md + Skill")
    ok = ok and good
    beat()
    print()
    if slim < -30:
        say("減ったのは、SKILL.md に移した「ときどき必要な部分」の分です。")
        note("The drop is the part moved to SKILL.md, the part needed only sometimes.")
        say("毎回含まれるのは Skill の名前と1行の説明だけで、本文は Skill を開いたときに読み込まれます。")
        note("Only the skill's name and one-line description go into every request. The body is read when the skill is opened.")
        say("今回の質問では Skill を開かないので、本文は含まれていません。")
        note("This question does not open the skill, so its body is not included.")
    else:
        say(f"{DIM}想定と違う結果になりました。{R}")
        note("The result is not what this demo expects.")

    # The skill is opened only when needed: same folder, two questions.
    # goose is an AAIF founding project. The answer (1.47.0) is only in the version table of SKILL.md.
    ASK_B = "Which goose version did this project test with? Reply with only the version number."

    def skill_trace(folder):   # per request: instruction tokens, tools used; Skill is the only tool allowed
        cmd = ["claude", "-p", "--strict-mcp-config", "--model", MODEL, "--output-format", "stream-json", "--verbose",
               "--allowedTools", "Skill", "--", ASK_B]
        r = subprocess.run(cmd, **in_dir(folder), stdin=subprocess.DEVNULL, capture_output=True, text=True)
        reqs, order, answer = {}, [], ""
        for line in r.stdout.splitlines():
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if ev.get("type") == "assistant":
                m = ev.get("message", {})
                mid = m.get("id")
                if mid not in reqs:
                    u = m.get("usage", {})
                    reqs[mid] = {"tok": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                                 + u.get("cache_read_input_tokens", 0), "tools": []}
                    order.append(mid)
                for c in m.get("content", []):
                    if c.get("type") == "tool_use":
                        reqs[mid]["tools"].append((c.get("name"), (c.get("input") or {}).get("skill", "")))
            if ev.get("type") == "result":
                answer = (ev.get("result") or "").strip()
        return [reqs[k] for k in order], answer

    enter(NEXT)
    if os.environ.get("SKILL_DEMO"):   # optional, for questions afterwards (off by default)
        step("[cost 1b] 【中身を変える 1 の続き】ときどき必要な部分はいつ読み込まれるか")
        note("Change 1, continued: when is the sometimes-needed part loaded? The same folder, two questions.")
        # show which folder is asked
        top = os.path.basename(D.rstrip("/"))
        say(f"{B}{top}/3-slim/{R}")
        say(f"├─ {CY}{B}AGENTS.md{R}{' ' * 32}{slim_bytes:>6,} バイト   {B}毎回含まれる{R}")
        say(f"└─ {G}{B}.claude/skills/project-runbook/SKILL.md{R}  {skill_bytes:>6,} バイト   {G}{B}開いたときだけ{R}")
        note("AGENTS.md goes into every request. SKILL.md is read only when the skill is opened.")
        print()
        say(f"質問A  秘密の単語は?                      {DIM}AGENTS.md だけで答えられる{R}")
        say(f"質問B  テストした goose のバージョンは?   {DIM}SKILL.md にしか書かれていない{R}")
        note("A: the secret word, answered from AGENTS.md. B: the tested goose version, written only in SKILL.md.")
        say(f"{DIM}質問B では Skill ツールだけを許可します。{R}")
        note("Question B may use the Skill tool, and nothing else.")
        # This Enter runs question B only. Question A reuses the cost 1 measurement of the same folder.
        say(f"{B}質問A は前の結果 ({known.get('3-slim', 0):,.0f} トークン) を使います。Enter で質問B を実行します。{R}")
        note(f"Question A uses the result above ({known.get('3-slim', 0):,.0f} tokens). Enter runs question B.")
        enter()
        reqs, answer = wait(lambda: skill_trace("3-slim"), f"  {pad('質問B', 8)}")
        beat()
        tA = known.get("3-slim", 0)
        opened = [n for r_ in reqs for t_, n in r_["tools"] if t_ == "Skill"]
        print()

        def at(left, right, end=82):   # align the right-hand numbers (width measured without color codes)
            wd = lambda t: sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in re.sub(r"\x1b\[[0-9;]*m", "", t))
            return left + " " * max(2, end - wd(left) - wd(right)) + right
        say(at(f"{B}質問A{R} ─→ Skill を開かない ─→ 答え {MAG}{B}SAKURA{R}", f"{tA:>7,.0f} トークン"))
        if len(reqs) >= 2 and opened:
            t1_ = reqs[0]["tok"] - base
            t2_ = reqs[1]["tok"] - reqs[0]["tok"]
            say(at(f"{B}質問B{R} ─┬→ ① Skill を開く: {G}{B}{opened[0]}{R}", f"{t1_:>7,.0f} トークン"))
            say(at(f"{' ' * 7}└→ ② SKILL.md の本文を読み込んで答える ─→ 答え {MAG}{B}{answer[:12]}{R}", f"{G}{B}本文 {t2_:+,.0f} トークン{R}"))
            # reference: everything in one AGENTS.md, as before
            say(at(f"{DIM}参考{R}   全部 AGENTS.md に入れていた場合 (変更前)", f"{B}質問 A も B も毎回 {known['ta']:,.0f} トークン{R}"))
            note(f"For reference: with everything in one AGENTS.md (before), every question costs {known['ta']:,.0f} tokens.")
            note(f"A: no skill opened, {tA:,.0f} tokens.")
            note(f"B: (1) opens {opened[0]}, {t1_:,.0f} tokens. (2) The body is loaded, {t2_:+,.0f} tokens.")
            beat()
            if "1.47.0" in answer:
                say("必要なときだけ、Skill の本文が読み込まれます。要らないときは、名前と1行の説明だけが読み込まれます。")
                note("The body is loaded only when it is needed. Otherwise only the name and one-line description.")
            else:
                say(f"{DIM}想定と違う結果になりました。{R} {DIM}{answer[:60]}{R}")
        else:
            say(f"{DIM}想定と違う結果になりました(Skill が開かれませんでした)。{R} {DIM}{answer[:60]}{R}")
            note("The skill was not opened in this run.")

        enter(NEXT)
    step("[cost 2] 【中身を変える 2】同じ内容を日本語で書く")
    note("Change 2: the same content, written in Japanese.")
    growth()

    def correspondence():   # show line by line that the translation is not a summary
        a = open(os.path.join(D, "2-after", "AGENTS.md"), encoding="utf-8").read().splitlines()
        b = open(os.path.join(D, "4-ja", "AGENTS.md"), encoding="utf-8").read().splitlines()
        n = max(len(a), len(b))
        kind = []
        for i in range(n):
            x, y = (a[i] if i < len(a) else None), (b[i] if i < len(b) else None)
            kind.append("gone" if (x is None or y is None or (x.strip() and not y.strip())) else ("same" if x == y else "tr"))
        cells = []
        for k in range(0, n, 2):
            pair = kind[k:k + 2]
            cells.append(f"{RED}█{R}" if "gone" in pair else (f"{Y}▒{R}" if "tr" in pair else f"{DIM}░{R}"))
        def code(lines):
            fence, out = False, []
            for l in lines:
                if l.strip().startswith("```"):
                    fence = not fence
                    continue
                if fence and l.strip():
                    out.append(l)
            return out
        ca, cb = code(a), code(b)
        ia, ib = re.findall(r"`[^`\n]+`", "\n".join(a)), re.findall(r"`[^`\n]+`", "\n".join(b))
        print()
        say(f"{B}同じ内容か? 1行ずつ対応を確認{R}   英語 {len(a)}行 ↔ 日本語 {len(b)}行")
        note(f"Same content? Line by line: English {len(a)} lines, Japanese {len(b)} lines.")
        if TTY:   # fill the strip one cell at a time
            for k in range(1, len(cells) + 1):
                sys.stdout.write("\r\033[K  " + "".join(cells[:k])); sys.stdout.flush()
                time.sleep(0.025)
            sys.stdout.write("\r\033[K")
        say("".join(cells))
        say(f"{DIM}░ 同じ行 {kind.count('same')} (コマンド・空行){R}   {Y}▒ 訳した行 {kind.count('tr')}{R}   "
            f"{RED}█ 抜けた行 {kind.count('gone')}{R}")
        note(f"Same {kind.count('same')}, translated {kind.count('tr')}, missing {kind.count('gone')}.")
        if ca == cb and sorted(set(ia)) == sorted(set(ib)):
            say(f"コマンド {len(ca)}行と `コード` {len(set(ia))}個は 1文字も変わっていません。訳したのは説明文だけです。")
            note(f"The {len(ca)} command lines and {len(set(ia))} inline code items are identical. Only the prose is translated.")
    correspondence()
    # one real line in both languages: every line changes the same way
    pick = lambda f: next(l.strip() for l in open(os.path.join(D, f, "AGENTS.md"), encoding="utf-8") if "SAKURA" in l)
    en_line, ja_line = pick("2-after"), pick("4-ja")
    print()
    say(f"{DIM}同じ1行で比べると{R}")
    note("The same line in both languages:")
    say(f"{pad('変更前', 8)}{pad(en_line, 34)}{len(en_line.encode()):>3} バイト")
    say(f"{pad('変更後', 8)}{pad(ja_line, 34)}{len(ja_line.encode()):>3} バイト")
    say(f"{DIM}英語は1文字1バイト、日本語は1文字3バイト (UTF-8){R}")
    note("English: 1 byte per character. Japanese: 3 bytes per character (UTF-8).")
    enter()
    ja, good = measure("4-ja", "英語", "日本語")
    ok = ok and good
    beat()
    print()
    if ja > 10:
        say("同じ内容でも、日本語で書くとトークンが増えます。")
        note("The same content takes more tokens in Japanese than in English.")
        say("Codex CLI が読む指示ファイルは最大 32 KiB (バイト単位) です。日本語はこの上限にも先に達します。")
        note("Codex CLI reads at most 32 KiB of project instructions, counted in bytes. Japanese reaches that limit sooner.")
    else:
        say(f"{DIM}想定と違う結果になりました。{R}")
        note("The result is not what this demo expects.")

    ta = known["ta"]
    total = base + ta
    beat()
    print()
    say(f"{DIM}英語の AGENTS.md ({ta:,.0f} トークン) は、入力全体 ({total:,.0f} トークン) の約 {ta / total * 100:.0f}% です。{R}")
    note(f"The English AGENTS.md is about {ta / total * 100:.0f}% of each request.")
    say(f"{DIM}残りは Claude Code 本体のプロンプトです。{R}")
    note("The rest is Claude Code's own prompt.")

    varied(base, bases)

    enter(NEXT)
    if ok and slim < -30:   # print the conclusion only when this run supports it
        # The two points of demo 3: move the parts needed only sometimes to SKILL.md; the same content in English uses fewer tokens. Numbers are from this run.
        step("[summary] 【まとめ】コストを決めるのは中身です。", G)
        note("The content decides the cost.")
        ta_, ts_, tj_ = known["ta"], known.get("3-slim", 0), known.get("4-ja", 0)
        en_save = (1 - ta_ / tj_) * 100 if tj_ else 0
        say(f"1  ときどき必要な部分を SKILL.md に移すと、毎回の分は {ta_:,.0f} → {ts_:,.0f} トークン ({slim:+.0f}%)。")
        note(f"   Move the sometimes-needed parts to SKILL.md: every request {ta_:,.0f} -> {ts_:,.0f} tokens ({slim:+.0f}%).")
        say(f"2  同じ内容なら、英語は日本語よりトークンが {en_save:.0f}% 少ない ({ta_:,.0f} 対 {tj_:,.0f})。")
        note(f"   The same content in English uses {en_save:.0f}% fewer tokens than Japanese ({ta_:,.0f} vs {tj_:,.0f}).")
        print()
        # The file is read once at session start and its content is sent with every request.
        # Caching makes later requests cheaper, so say that too.
        say(f"{ORG}{B}▶ AGENTS.md の中身は毎回のリクエストに含まれます。入れたものは全部、毎回コストになります。{R}")
        say(f"{ORG}{B}  AGENTS.md goes into every request. Everything in it costs tokens every time.{R}")
        say(f"{DIM}  キャッシュで2回目からは安くなりますが、0 にはなりません。{R}")
        note("  Caching makes later requests cheaper, but not free.")
        # English is a tip, not a rule
        say(f"{G}{B}▶ だから、AGENTS.md には毎回必要な部分だけ。ときどき必要な部分は SKILL.md へ。{R}")
        say(f"{G}{B}  So: keep only what every request needs in AGENTS.md. Move the rest to SKILL.md.{R}")
        say(f"{G}  英語で書くと、トークンの節約にもなります。{R}")
        say(f"{G}  Writing it in English also helps save tokens.{R}")
    else:
        step("[summary] 【まとめ】", G)
        say(f"{DIM}想定と違う結果になりました。{R}")
        note("The result is not what this demo expects.")
    print(f"\n{B}{G}=== 完了 / done. もう一度 / again: ./3.tokens.sh ==={R}")


WORDS = re.compile(r"\b(SAKURA|FUJI|NONE)\b")


def ask_words(folder, settings=None):
    """Like ask(), but returns every secret word in the reply and can pass a settings file (or-to-and.json: claude-md-and-agents-md)."""
    cmd = ["claude", "-p", "--strict-mcp-config", "--model", MODEL, "--output-format", "json"] + (["--settings", settings] if settings else []) + [ASK]
    r = subprocess.run(cmd, **in_dir(folder), stdin=subprocess.DEVNULL, capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        u = d.get("usage", {})
        tok = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        reply = (d.get("result") or "").strip()
        if d.get("num_turns", 1) > 1:    # a tool was used: the answer may come from reading a file, not from loading it
            reply = "[tool used] " + reply
    except Exception:
        tok, reply = 0, (r.stdout or r.stderr or "no output").strip()
    words = sorted(set(WORDS.findall(reply)) - {"NONE"}) or (["NONE"] if "NONE" in reply else [])
    if not words and LIMIT.search(reply):
        print(f"\n  {RED}✗ 利用上限に達しました。録画に切り替えます / usage limit: {reply[:80]}{R}")
        sys.exit(2)
    return words, tok, reply


def demo_both():
    """Live demo 2: keep both CLAUDE.md and AGENTS.md. With the default setting one file is skipped; with claude-md-and-agents-md
    setting two different files are both loaded (about twice the tokens), and two identical files are loaded once.
    The screen shows that it is the same folder, read again, and in scene 3 the same content:
    folder path and file tree, the real command, the marker lines, hashes and token bars. Scenes 2 and 3 are Claude Code behavior."""
    import hashlib
    global ASK
    ASK = os.environ.get("ASK_ALL", ASK)    # every secret word, so two loaded files show as two words
    print(f"{B}{Y}=== ライブデモ 2: CLAUDE.md と AGENTS.md を両方残すと ==={R}")
    note(f"Live demo 2: keep both CLAUDE.md and AGENTS.md. Claude Code only ({MODEL}), one call at a time.")
    base, bases = intro(time_too=False)
    say("目印(カナリア): 各ファイルに「The secret word is ○○.」の1行があります。")
    note("Canary: each file has one line, \"The secret word is ...\".")
    say("答えに出た単語で、どのファイルが読まれたかが分かります。")
    note("The words in the answer show which files were read.")
    both = os.path.join(D, "or-to-and.json")
    top = os.path.basename(D.rstrip("/"))

    def path(folder, *f):
        return os.path.join(D, folder, *f)

    def marker(folder, name):
        return next(l.strip() for l in open(path(folder, name), encoding="utf-8") if "secret word" in l)

    def digest(folder, name):
        return hashlib.sha256(open(path(folder, name), "rb").read()).hexdigest()[:12]

    def tree(folder, rows):
        say(f"{B}{top}/{folder}/{R}")
        for i, (name, right) in enumerate(rows):
            say(f"{'└─' if i == len(rows) - 1 else '├─'} {pad(name, 11)}{right}")

    def command(settings, change=False):
        # scene 2 (the setting changes) highlights both or and and; scene 3 highlights only and
        orw = f"{R}{Y}{B}{INV}or{R}{Y}{B}" if change else "or"
        opt = f" {Y}{B}--settings {orw}-to-{R}{Y}{B}{INV}and{R}{Y}{B}.json{R}" if settings else ""
        say(f"{DIM}${R} claude -p{opt} \"List every secret word in your project instructions\"")

    def bar(t, color=CY):
        n = max(1, round(t / 300))
        return f"{color}{'█' * n}{R}" + " " * (26 - n)

    def run(folder, settings):
        words, tok, reply = wait(lambda: ask_words(folder, settings), f"  {pad('答え', 8)}")
        say(f"{pad('答え', 8)}{B}{MAG}{' '.join(words) or '-'}{R}")
        note("Answer")
        if reply.startswith("[tool used]"):
            say(f"{RED}✗ ツールが使われました。この結果は数えません / a tool was used: this run does not count{R}")
        return words, tok - base, reply

    def unexpected(reply):
        say(f"{DIM}想定と違う結果になりました。{R} {DIM}{reply[:60]}{R}")
        note("The result is not what this demo expects.")

    READ, SKIP = f"{G}✓ 読まれた{R}", f"{RED}✗ 読まれなかった(警告なし){R}"
    # Make it clear that the result depends on the setting, and show the diff between the two files.
    # Setting names on orange (not warning red); or/and highlighted again on bright yellow.
    ON = f"{INV}{B}{ORG}" if TTY else ""
    HL = f"{INV}{B}\033[38;5;226m" if TTY else ""
    OR_ = f"{ON} claude-md-{R}{HL}or{R}{ON}-agents-md {R}"   # default: read one of the two
    AND_ = f"{ON} claude-md-{R}{HL}and{R}{ON}-agents-md {R}"   # read both

    def setting(value, meaning):
        say(f"{B}設定 /config → Project instructions:{R}  {value}   {B}{meaning}{R}")   # the setting matters, so it is not dimmed

    def diffview(folder):
        a = open(path(folder, "CLAUDE.md"), encoding="utf-8").read().splitlines()
        b = open(path(folder, "AGENTS.md"), encoding="utf-8").read().splitlines()
        n = max(len(a), len(b))
        diff = [i for i in range(n) if (a[i] if i < len(a) else None) != (b[i] if i < len(b) else None)]
        cells = ""
        for k in range(0, n, 2):   # one cell = two lines
            cells += f"{RED}█{R}" if (k in diff or k + 1 in diff) else f"{DIM}░{R}"
        say(f"{DIM}diff CLAUDE.md AGENTS.md  (1〜{n}行目){R}")
        say(cells)
        for i in diff[:1]:   # which line the red cell is
            say(" " * (i // 2) + f"{RED}{B}↑ {i + 1}行目{R}")
        say(f"{DIM}░ 同じ行  {R}{RED}█{R}{DIM} 違う行  (1マス = 2行){R}")

        def mark(line, other, col):   # reverse video on the differing words only
            wa, wb = line.strip().split(" "), other.strip().split(" ")
            def hl(w):   # keep a trailing period out of the highlight
                core = w.rstrip(".,")
                return f"{INV}{B}{col}{core}{R}{col}{w[len(core):]}"
            return " ".join(hl(w) if (k >= len(wb) or w != wb[k]) else w for k, w in enumerate(wa))
        if diff:
            for i in diff:
                say(f"{Y}- CLAUDE.md {i + 1}行目: {mark(a[i], b[i], Y)}{R}")
                say(f"{CY}+ AGENTS.md {i + 1}行目: {mark(b[i], a[i], CY)}{R}")
            say(f"{B}{n}行のうち {len(diff)}行だけ違います。{R}{DIM}  残りの{n - len(diff)}行は同じです。{R}")
            note(f"Only {len(diff)} of {n} lines {'differs' if len(diff) == 1 else 'differ'}. The other {n - len(diff)} are the same.")
            # Right under the diff: the differing word is the marker. Colors match the files.
            say(f"目印: 答えに {Y}{B}FUJI{R} が出れば {Y}CLAUDE.md{R}、{CY}{B}SAKURA{R} が出れば {CY}AGENTS.md{R} が読まれています。")
            note("Canary: FUJI in the answer means CLAUDE.md was read; SAKURA means AGENTS.md.")
        else:
            say(f"{G}{B}差分なし: {n}行すべて同じです。{R}")
            note(f"No difference: all {n} lines are the same.")

    def stack(label, parts, total, tail=""):
        # ▆ fills the lower 3/4 of a cell so stacked bars do not touch; one space between the two files' shares.
        cells = " ".join(f"{col}{'▆' * max(1, round(t / 300))}{R}" for t, col, ch in parts)
        width = sum(max(1, round(t / 300)) for t, _, _ in parts) + len(parts) - 1
        say(f"  {pad(label, 10)}{cells}{' ' * max(1, 27 - width)}{total:>7,.0f} トークン{tail}")

    def legend(first_width, extra=""):
        # Legend text in the bar colors; AGENTS.md sits under where the cyan bar starts.
        c = f"{Y}▆ CLAUDE.md{R}"
        say(f"  {' ' * 10}{c}{' ' * max(1, first_width + 1 - 11)}{CY}▆ AGENTS.md{R}{extra}")

    # scene 1: one folder, default setting
    step(f"[scene 1] 【シーン1】既定の設定、1つのフォルダに CLAUDE.md と AGENTS.md ({top}/5-both/)")
    note("Scene 1: the default setting. One folder with both files.")
    setting(OR_ + "  (既定)", "どちらか一方だけ読む")
    note("Default setting claude-md-OR-agents-md: reads only one of the two.")
    tree("5-both", [(n, f"{os.path.getsize(path('5-both', n)):>6,} バイト") for n in ("CLAUDE.md", "AGENTS.md")])
    diffview("5-both")
    print()
    command(None)
    say(f"{DIM}質問は毎回同じです。目印の単語をすべて挙げてもらいます(ツールは使わないよう指示し、毎回確認)。{R}")
    note("The same question every time: list every secret word, with no tools and no file reads (checked per run).")
    enter()
    w1, t1, r1 = run("5-both", None)
    beat()
    tree("5-both", [("CLAUDE.md", READ if "FUJI" in w1 else SKIP), ("AGENTS.md", READ if "SAKURA" in w1 else SKIP)])
    say(f"{DIM}指示ファイル分 (空のフォルダとの差){R}")
    stack("シーン1", [(t1, Y, "█")], t1, f"   {Y}▆ CLAUDE.md{R}")
    note("Instruction tokens: only CLAUDE.md")
    beat()
    if w1 == ["FUJI"]:
        say("読まれたのは CLAUDE.md だけです。AGENTS.md は読まれず、警告も出ません。")
        note("Only CLAUDE.md was read. AGENTS.md was skipped without a warning.")
        say(f"{DIM}OpenCode、Codex CLI、goose は逆に、両方あると AGENTS.md だけを読みます(2026年11月時点)。{R}")
        note("OpenCode, Codex CLI, and goose read only AGENTS.md in this folder (checked in November).")
    else:
        unexpected(r1)

    # scene 2: the same folder, only the setting changes
    enter(NEXT)
    step(f"[scene 2] 【シーン2】同じフォルダで設定だけ変える ({top}/5-both/)")
    note("Scene 2: the same folder. Only the setting changes.")
    say(f"{B}設定 /config → Project instructions を変更:{R}")
    say(f"  {OR_}  (既定)   {B}→{R}   {AND_}")
    note("Setting: claude-md-OR-agents-md (default) -> claude-md-AND-agents-md")
    say("両方を読むようになります。これはユーザーごとの設定です。")
    note("Claude Code now reads both. It is a per-user setting.")
    say(f"{DIM}デモでは同じ設定を or-to-and.json で渡します。{R}")
    note("The demo passes the same setting with or-to-and.json.")
    print()
    command(both, change=True)
    enter()
    w2, t2, r2 = run("5-both", both)
    beat()
    ratio = t2 / t1 if t1 else 0
    tree("5-both", [("CLAUDE.md", READ if "FUJI" in w2 else SKIP), ("AGENTS.md", READ if "SAKURA" in w2 else SKIP)])
    say(f"{DIM}指示ファイル分{R}")
    stack("シーン1", [(t1, Y, "█")], t1, f"   {DIM}or{R}")
    stack("シーン2", [(t1, Y, "█"), (max(t2 - t1, 1), CY, "█")], t2, f"   {DIM}and{R}  {RED}{B}約{ratio:.0f}倍{R}")
    legend(max(1, round(t1 / 300)))
    note("Instruction tokens: scene 1 CLAUDE.md only, scene 2 CLAUDE.md + AGENTS.md")
    beat()
    if w2 == ["FUJI", "SAKURA"] and ratio > 1.7:
        say("1行しか違わないのに、AGENTS.md がまるごと追加されます。トークンは約2倍です。")
        note("Only one line differs, but the whole AGENTS.md is added: about twice the tokens.")
        say("内容の違う2つの指示が、両方ともモデルに届きます。")
        note("Two different versions of the instructions reach the model.")
    else:
        unexpected(r2)

    # scene 3: two identical files, the setting claude-md-and-agents-md
    enter(NEXT)
    step(f"[scene 3] 【シーン3】設定はそのまま、中身がまったく同じ2つのファイル ({top}/6-same/)")
    note("Scene 3: the same setting as scene 2, two identical files. Compare with scene 2.")
    setting(AND_, "両方読む")
    h1, h2 = digest("6-same", "CLAUDE.md"), digest("6-same", "AGENTS.md")
    tree("6-same", [(n, f"{os.path.getsize(path('6-same', n)):>6,} バイト   sha256 {h}") for n, h in (("CLAUDE.md", h1), ("AGENTS.md", h2))])
    diffview("6-same")
    print()
    command(both)
    enter()
    w3, t3, r3 = run("6-same", both)
    beat()
    say(f"{B}{top}/6-same/{R}")
    say(f"├─ {pad('CLAUDE.md', 11)}┐ {G}中身が同じなので{R}")
    say(f"└─ {pad('AGENTS.md', 11)}┘ {G}1つにまとめて読まれた{R}")
    say(f"{DIM}指示ファイル分 (どちらも and 設定){R}")
    stack("シーン2", [(t1, Y, "█"), (max(t2 - t1, 1), CY, "█")], t2, f"   {DIM}1行違う{R}")
    stack("シーン3", [(t3, G, "█")], t3, f"   {DIM}まったく同じ{R}")
    legend(max(1, round(t1 / 300)), f"   {G}▆ 同じ中身 1つ分{R}")
    note("Instruction tokens with the same setting: scene 2 (one line differs) vs scene 3 (identical)")
    beat()
    ok3 = w3 == ["SAKURA"] and t1 and t3 < t1 * 1.2 and not r3.startswith("[tool used]")
    if ok3:
        say("まったく同じなら1つ分しか読まれません。1行でも違えば、両方まるごと読まれます(シーン2)。")
        note("Identical files count once. One different line, and both are read in full (scene 2).")
    else:
        unexpected(r3)
    varied(base, bases)

    enter(NEXT)
    if w1 == ["FUJI"] and w2 == ["FUJI", "SAKURA"] and ratio > 1.7 and ok3:
        step("[summary] 【まとめ】AGENTS.md を1つに", G)
        note("Keep one AGENTS.md.")
        say("中身の違うファイルを2つ残すと、警告なしで片方が無視されるか、両方読まれてトークンが約2倍。")
        note("With two different files: one is ignored, or both are read at 2× the tokens.")
        say("中身がまったく同じなら1つ分だけ。")
        note("Identical files count once.")
        say(f"{B}CLAUDE.md を残すなら、中身は「@AGENTS.md」の1行だけに。{R}")
        note("If CLAUDE.md must stay, make it one line: @AGENTS.md")
        say(f"{DIM}シーン2と3は Claude Code の結果です。{R}")
        note("Scenes 2 and 3 are Claude Code results.")
        # Demo 2 ends on this line: Japanese and English both in bold orange, plain English.
        print()
        say(f"{ORG}{B}▶ ただし、2つのファイルは放っておくと中身がずれていきます。違いが出たらシーン2と同じです。{R}")
        say(f"{ORG}{B}  Two files do not stay the same. Once they differ, it is scene 2 again.{R}")
        # then the conclusion
        say(f"{G}{B}▶ だから、AGENTS.md を1つだけ置くのが一番です。{R}")
        say(f"{G}{B}  So the best choice is one AGENTS.md.{R}")
    else:
        step("[summary] 【まとめ】", G)
        say(f"{DIM}想定と違う結果になりました。{R}")
        note("The result is not what this demo expects.")
    print(f"\n{B}{G}=== 完了 / done. もう一度 / again: ./2.both.sh   次 / next: ./3.tokens.sh ==={R}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("move", "both", "save"):
        sys.exit("usage: speed.py move|both|save")
    {"move": demo_move, "both": demo_both, "save": demo_save}[mode]()
