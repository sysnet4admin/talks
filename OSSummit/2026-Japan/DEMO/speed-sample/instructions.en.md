# Project instructions

The secret word is SAKURA.

# One Folder, Four Agents: Live Demo

> Open Source Summit Japan 2026. Live demo for "One .md File for Every AI Agent: Gains, Losses, and Costs".
> The same question goes to Claude Code, OpenCode, Codex CLI, and goose in the same folder. Each instruction file
> holds a different secret word, so the answer shows which file each agent actually loaded.

## What it shows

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

# 2) The live runner: five scenes, one Enter each. Run it again as often as you like.
./scripts/1.demo.sh

# 3) Clean up when you are done (removes the demo folders only)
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
| `scripts/1.demo.sh` | The live runner (Japanese step titles, English notes) |
| `scripts/race.py` | Asks the four agents at once and draws the live view |
| `scripts/repeat.py` | Repeated measurement: one agent at a time, shuffled, with an A/A control |
| `scripts/analyze.py` | Summary of a `repeat.py` run |
| `scripts/9.cleanup.sh` | Removes the demo folders |
| `config/opencode.json` | OpenCode settings: the local model and the no-tool demo agent `ask` |

The measurement study behind the talk (210 runs on Claude Code, 80 runs on OpenCode) is at
https://github.com/sysnet4admin/Research/tree/main/agentic-ai/agents-md-migration.
