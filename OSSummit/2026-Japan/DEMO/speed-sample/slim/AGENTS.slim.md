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

Setup, running, versions and troubleshooting are in the project-runbook skill.
