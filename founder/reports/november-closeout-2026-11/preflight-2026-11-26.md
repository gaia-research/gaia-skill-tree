# Preflight — 2026-11-26

Lead: Claude Opus 5.5 (High), local Claude Code inside Herdr (`HERDR_ENV=1`, workspace `w3F`, Herdr 0.9.5, server running).

| Check | Command | Result |
|---|---|---|
| Herdr | `herdr status` | client/server 0.9.5, protocol 22, compatible |
| Agy models | `agy models` | `gemini-4-neon-{low,medium,high,xhigh}`, `gemini-4-hydrogen-{low,medium,high,xhigh}`, `gemini-pro-orchestrator-neon` present |
| Pi catalog | `pi --list-models sol\|hydrogen\|terra\|luna\|astra` | `openai-codex/gpt-6.2-sol`, `antigravity/gemini-4-hydrogen`, `openai-codex/gpt-6.1-terra`, `openai/gpt-6-luna`, `openai/gpt-6.2-astra` present |
| Pi agent defs | `~/.pi/agent/agents/*.md` | `worker-hydrogen`, `worker-neon`, `scout-luna`, `planner-sol-shared`, `advisor-astra`, `reviewer` (Terra) present |
| Rive MCP | session tool list | **not connected** |
| Codex image harness | roster | **not authorized** in this campaign |
| Git identity | `git config user.*` | `Marcus Tiongson <153011150+mbtiongson1@users.noreply.github.com>` (approved noreply) |

Catalog presence proves the models are listed, not that quota remains. Each lead runs the canonical Pi subagent preflight (one trivial dispatch per seat it intends to use) and records seat, model, effort and outcome in its lane handoff before real work.

Quota state: not observable from the Lead seat; leads report exhaustion as `BLOCKED: quota` with the provider message verbatim.
