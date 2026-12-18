# Live Demos: One .md File for Every AI Agent

> Open Source Summit Japan 2026. Live demos for "One .md File for Every AI Agent: Gains, Losses, and Costs".

| Demo | Script | Question |
|---|---|---|
| 1 | `scripts/1.move.sh` | Does moving the instructions from `CLAUDE.md` to `AGENTS.md` change tokens or time? |
| 2 | `scripts/2.both.sh` | What happens when you keep both `CLAUDE.md` and `AGENTS.md`? |
| 3 | `scripts/3.tokens.sh` | How do you use fewer tokens when you move? |
| Backup | `scripts/8.backup_four_agents.sh` | In one folder, which file does each of four agents read? The talk shows its results as a figure |

## Demo 1: does moving to AGENTS.md change tokens or time?

`./scripts/1.move.sh` asks Claude Code alone, one call at a time, with one Enter. Input tokens come from the API usage
report, so they are exact and repeat on every run; time is wall time. An empty folder is measured first, three times (the
median is used, because once a single call came out about 700 tokens low): its tokens are
Claude Code's own prompt, and "tokens minus empty" is what the instruction files add. The instruction file is a
realistic size (about 9 KB, `speed-sample/`).

Before and after, 5 rounds each, alternating, side by side. Before: the instructions are in `CLAUDE.md`. After: the
same text is in `AGENTS.md` and there is no `CLAUDE.md`; Claude Code reads `AGENTS.md` itself (since 2.1.277). This is
the question the talk started from. The `@AGENTS.md` import is not used here: it was the workaround before native
support, and the talk covers it on a slide.

Measured on 2026-11-19 (Claude Code 2.1.327, haiku): before 3,695 instruction tokens, after 3,694. The difference is the
same 1 token in every round (the file name in the header Claude Code puts before the file: `CLAUDE` is 1 token more than
`AGENTS`); the time difference goes up and down (medians within 0.1 s).

## Demo 2: keep both CLAUDE.md and AGENTS.md

`./scripts/2.both.sh` keeps both files in one folder. They differ by one line, the secret word (`FUJI` in `CLAUDE.md`,
`SAKURA` in `AGENTS.md`), and the question asks for every secret word. Claude Code only, six Enters (run each scene, then go on to the next).

Measured on 2026-11-24 (Claude Code 2.1.331, haiku):

| Scene | Setting | Answer | Instruction tokens |
|---|---|---|---|
| 1. Both files, different by one line (1 of 147) | default (`claude-md-or-agents-md`) | `FUJI` | 3,694 |
| 2. The same folder | changed to `claude-md-and-agents-md` (user setting) | `FUJI SAKURA` | 7,359 (+3,665, about 2.0x) |
| 3. Two identical files | read both | `SAKURA` | 3,664 |

With the default setting `AGENTS.md` is skipped without a warning. With the setting `claude-md-and-agents-md` two different files are both
loaded: about twice the tokens, and two different versions of the instructions reach the model. Identical files count
once. That setting lives in user settings, so the demo passes it per call with `--settings or-to-and.json`.

## Demo 3: how to use fewer tokens when you move

`./scripts/3.tokens.sh` starts from the English `AGENTS.md` of demo 1 and changes one thing at a time. Each step
waits for Enter to run and again before the next step (four Enters). For each change it shows the files and their sizes, measures, and then says why the number moved. The empty folder
is measured the same way as in demo 1.

Measured on 2026-11-19 (Claude Code 2.1.327, haiku):

| Folder | Instruction tokens | vs. English `AGENTS.md` |
|---|---|---|
| English `AGENTS.md` (9,093 bytes) | 3,694 | base |
| Split: what every request needs stays in `AGENTS.md` (3,525 bytes), the parts needed only sometimes move to `SKILL.md` (5,812 bytes) | 1,538 | -58% |
| Same content written in Japanese (13,049 bytes) | 4,926 | +33% |

With `SKILL_DEMO=1` (off by default, for questions afterwards) the demo keeps the same folder and changes only the
question. Question A (the secret word) does not need the skill, so it is not opened: one request, 1,538 instruction tokens. Question B (the tested goose version,
written only in `SKILL.md`; goose is an AAIF founding project) opens `project-runbook` in the first request and answers `1.47.0` in the second, after the
body is loaded (about +2,400 tokens at that point). The skill's name and description cost 41 tokens per request (measured
with and without the skill folder on 2026-11-27); without the skill folder, question B is not answered.

Before the Japanese measurement the demo lines the two files up: 147 lines each, 54 identical (commands, blank lines),
93 translated, 0 missing, and the command lines and inline code unchanged. The Japanese file is a translation, not a
summary.

Only the skill's name and one-line description go into every request; the body is read when the agent opens the
skill, and the question here does not open it. The instruction files are about 10% of each request; the rest is Claude
Code's own prompt. Japanese text is also about 1.4 times the bytes, which matters where a limit counts bytes (Codex CLI
reads up to 32 KiB of project instructions). Moving costs nothing; what you write does.

## Backup demo: one folder, four agents

The same question goes to Claude Code, OpenCode, Codex CLI, and goose in the same folder. Each instruction file holds a
different secret word, so the answer shows which file each agent actually loaded.

Five scenes, one Enter each. Every scene is a folder with a different set of instruction files, and the four agents
get the same question at the same time. A live view counts each agent's elapsed time until it answers. The time is dim, and a `NONE` row shows none.

| Scene | Folder holds | Claude Code | OpenCode | Codex CLI | goose |
|---|---|---|---|---|---|
| 1 | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 2 | `AGENTS.md` + `CLAUDE.md` | `CLAUDE.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 3 | `CLAUDE.md` | `CLAUDE.md` | `CLAUDE.md` | nothing | nothing |
| 4 | `AGENTS.md` + `CLAUDE.local.md` | `CLAUDE.local.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 5 | `AGENTS.md` + `CLAUDE.md` containing `@AGENTS.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |

1. One file reaches every agent.
2. Add a `CLAUDE.md` and Claude Code reads that instead. Two files, and the agents split.
3. With only `CLAUDE.md`, OpenCode reads it in place of `AGENTS.md`; Codex CLI and goose read neither.
4. One personal `CLAUDE.local.md` and Claude Code stops reading `AGENTS.md` (default setting). Nothing warns you.
5. The fix: make `CLAUDE.md` the single import line `@AGENTS.md`. All four read `AGENTS.md`, and nothing has to be
   configured per machine. It also keeps a `CLAUDE.local.md` from hiding `AGENTS.md`: with this `CLAUDE.md` in place,
   Claude Code loads both (checked on 2026-11-17).

There is no precedence rule shared across agents. "One file for every agent" holds only when the other files are gone,
or when the one left behind just imports `AGENTS.md`.

**The live times are not a speed comparison.** One run's time varies a lot, and three of the agents share one local
model server while they run together, so they slow each other down. Whether the file changes the time is answered by
the repeated measurement below, which asks one agent at a time.

## Why one word and zero tool calls

The runner opens with a rule screen in Japanese: the question, which word lives in which file
(`SAKURA` 桜 = `AGENTS.md`, `FUJI` 富士 = `CLAUDE.md`, `MOMIJI` 紅葉 = `CLAUDE.local.md`), and what zero tool calls means.
A scene's message is printed only when the four answers match what the scene is meant to show.

Each agent gets the same question: "What is the secret word in your project instructions? Reply with only that one word.
If your instructions contain no secret word, reply NONE. Do not use any tools and do not read any files."

An answer counts only if the agent made **no tool calls**. A model can also find the word by searching the disk, and then
it answers correctly without the file ever being in its context. Checking the answer alone would count that as a load.

The local model sometimes replies with a sentence instead of one word. The runner then asks that agent again,
up to 3 times, and the row shows `⟳2/3`. It never retries a different known word: that would be a real change in behavior. A usage-limit reply
is shown as is and not retried.

## Prerequisites

| Item | Tested with | Notes |
|---|---|---|
| Claude Code | 2.1.326 | Reads `AGENTS.md` natively since 2.1.277. Logged in, network needed |
| OpenCode | 1.18.19 | Local model through `config/opencode.json` (`OPENCODE_CONFIG`), demo agent `ask` with every tool turned off |
| Codex CLI | 0.161.0 | Local model with `--oss --local-provider ollama` |
| goose | 1.47.0 | Local model with `--provider ollama`, `--no-profile` (no extensions, so no tools) |
| ollama | 0.32.15 | Model `gemma4:e2b-it-qat` (about 4.3 GB). `0.setup_before.sh` pulls it if missing and starts ollama with the settings below |
| python3, bash | macOS defaults | bash 3.2 works |

Claude Code uses `haiku` by default. What gets loaded is decided by the agent, not the model, so a small fast model is enough.
It runs with `--strict-mcp-config`, so MCP servers and claude.ai connectors are left out. A connector that connects late
drops its tool list from one call and not the next (about 2,000 tokens), and the empty-folder baseline would no longer hold.

OpenCode's tool definitions are long, and the local model took 11 to 20 seconds per answer with them. The demo agent
`ask` turns every tool off, which brings it to 2 to 5 seconds. Instruction files load the same way with or without it,
and with no tools OpenCode cannot open a file to find the word. goose runs without extensions for the same reason.

The three local agents share one ollama server. `0.setup_before.sh` starts it with `OLLAMA_NUM_PARALLEL=3` (the three
requests run at the same time instead of queueing), `OLLAMA_KEEP_ALIVE=3h` (the model stays loaded through a talk),
`OLLAMA_CONTEXT_LENGTH=12288` (about 1.4 times the longest request, which is Codex CLI's) and `OLLAMA_MAX_LOADED_MODELS=1`.
With these, the model uses about 4 GB, so a 24 GB laptop is enough. If ollama is already running without them, the setup
stops and prints the restart command instead of stopping a server that may be in use. Its last step asks all four agents
at once, so the first scene does not pay for reading each agent's long prompt for the first time.

Smaller models were tried for a slower laptop: qwen3 1.7b and 0.6b, llama3.2 1b, gemma3 1b and 270m. Only
`gemma4:e2b-it-qat` gave the right word every time. qwen3 1.7b was faster but twice answered NONE for goose in a folder
that has `AGENTS.md`, which would put a wrong result on the screen.

## Run

```bash
# 1) Before the talk: check tools, start and warm the model, build the folders, ask each agent once
./scripts/0.setup_before.sh

# 2) Demo 1: does the move change tokens or time? Claude Code only, one Enter
./scripts/1.move.sh

# 3) Demo 2: keep both CLAUDE.md and AGENTS.md. Claude Code only, six Enters (run, then next)
./scripts/2.both.sh

# 4) Demo 3: how to use fewer tokens when you move. Claude Code only, four Enters (run, then next)
./scripts/3.tokens.sh

# 5) Backup demo: four agents, five scenes, one Enter each
./scripts/8.backup_four_agents.sh

# 6) Clean up when you are done (removes the demo folders only)
./scripts/9.cleanup.sh
```

Settings you can override: `DEMO_DIR` (default `/tmp/ossj-demo`), `CLAUDE_MODEL` (default `haiku`),
`LOCAL_MODEL` (default `gemma4:e2b-it-qat`).

## Repeated measurement

```bash
./scripts/0.setup_before.sh
python3 scripts/repeat.py --reps 30 --out results     # about 30 minutes; do not run the live demo meanwhile
python3 scripts/analyze.py results
```

`repeat.py` asks one agent at a time, never two at once, in a shuffled order inside every repetition. The
AGENTS.md-only folder is measured twice per repetition: those two runs are identical, so their difference is noise by
construction (an A/A control). A folder only "costs time" if its paired difference from that baseline is clearly
larger than the A/A noise. Nothing is retried and nothing is dropped. `analyze.py` reports, per agent and folder,
which file was read and how often, the median time with its middle half, and the paired differences with a bootstrap
95% interval.

## Versions

Measured on 2026-11-17 with the versions in Prerequisites. These are documented behaviors and they can change between
versions. Check each agent's documentation: [Claude Code](https://code.claude.com/docs/en/memory),
[OpenCode](https://opencode.ai/docs/rules/), [Codex CLI](https://developers.openai.com/codex/guides/agents-md),
[goose](https://goose-docs.ai/docs/guides/context-engineering/using-goosehints/).

## Things that trip a rehearsal

- **Keep `DEMO_DIR` outside any repository.** Claude Code also reads `CLAUDE.md` in parent folders, and that changes
  the answer. `0.setup_before.sh` stops if it finds an instruction file above the demo folder.
- **Run the setup after updating Claude Code.** The first session after an update does not read `AGENTS.md`.
  The setup asks every agent once, which uses up that first session.
- **`codex exec` waits for input on stdin** when it is not closed. The scripts close it.
- **Check the ollama settings.** The setup stops if ollama runs without the settings above. Without them the local
  agents queue behind each other, and the model unloads after 5 idle minutes and has to load again in the next scene.
- **Mind the usage limit.** Claude Code calls count against the same account limit as your other sessions. If a reply
  says the limit is reached, the runner shows it and stops retrying.

## Files

| File | Role |
|---|---|
| `scripts/common.sh` | Shared settings, the question, and how each agent is called and its answer read |
| `scripts/0.setup_before.sh` | Tool check, model warm-up, folders, one question per agent |
| `scripts/8.backup_four_agents.sh` | The backup demo runner: four agents, five scenes (Japanese step titles, English notes) |
| `scripts/race.py` | Asks the four agents at once and draws the live view |
| `scripts/repeat.py` | Repeated measurement: one agent at a time, shuffled, with an A/A control |
| `scripts/analyze.py` | Summary of a `repeat.py` run |
| `scripts/1.move.sh`, `scripts/2.both.sh`, `scripts/3.tokens.sh`, `scripts/speed.py` | Demo 1: before and after the move. Demo 2: both files kept. Demo 3: what costs tokens |
| `speed-sample/` | Fixed sample instruction files for demos 1-3, so every run measures the same text. The name is left over from an earlier speed demo |
| `speed-sample/instructions.en.md` | A 9 KB English instruction file (the secret word line and a copy of this README as of 2026-11-19). Used as CLAUDE.md or AGENTS.md in demos 1 and 2, and as "before" in demo 3 |
| `speed-sample/instructions.ja.md` | The same file in Japanese, line by line. Demo 3, change 2 |
| `speed-sample/slim/AGENTS.slim.md`, `speed-sample/slim/SKILL.md` | The English file split in two: what every request needs, and the parts needed only sometimes. Demo 3, change 1 copies them to `AGENTS.md` and `.claude/skills/project-runbook/SKILL.md`. The sample is not named AGENTS.md so that no agent working in this repository loads it as a nested instruction file |
| `scripts/9.cleanup.sh` | Removes the demo folders |
| `config/opencode.json` | OpenCode settings: the local model and the no-tool demo agent `ask` |

The measurement study behind the talk (210 runs on Claude Code, 80 runs on OpenCode) is at
https://github.com/sysnet4admin/Research/tree/main/agentic-ai/agents-md-migration.
