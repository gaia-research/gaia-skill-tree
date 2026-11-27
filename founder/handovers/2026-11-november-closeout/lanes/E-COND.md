# Lane E-COND — /gaia-monthly-closeout conductor (#2194)

- **Umbrella:** `#2527`
- **Issue:** `#2194`
- **Branch:** `infra/gaia-monthly-closeout-2194` -> `dev/november-2026-cosmetics`
- **PR:** `#2536` (`https://github.com/gaia-research/gaia-skill-tree/pull/2536`) — ready (`isDraft: false`), unmerged
- **Reviewed code SHA:** `5bac600914eb1efa4be7fa893431f57b0f4acef3` (with the follow-up handoff commit adding this file)
- **Status:** `READY FOR REVIEW`

## Summary of deliverables

- **Conductor skill:** `.agents/skills/gaia-monthly-closeout/SKILL.md` and byte-identical mirror `.claude/skills/gaia-monthly-closeout/SKILL.md` (composes canonical skills by reference without copying their logic, follows `CONTEXT.md` vocabulary and `docs/agents/model-family-guidance.md` with zero hardcoded model rosters).
- **Deterministic primitives:** `scripts/monthly_closeout/{__init__,__main__,schema,coverage,parity,inventory,report,cli}.py` covering:
  - Strict exclusive next-month UTC cutoff bounds (`<next-month>-01T00:00:00Z`), provisional-to-final `--resume`, `headCommitAtUtc < cutoffUtc` verification, and `--now` restricted strictly to `--fixture`.
  - Baseline temporal provenance and 6-category `activitySources` receipts.
  - Source-to-projection parity across `docs/graph/ledger/data.json`, `docs/api/v1/leaderboard.json`, and `docs/graph/named/index.json`.
  - Completed-outcome and stage reconciliation for independent verifications, plus fail-closed `validate-ledger`.
  - Pipeline telemetry, prioritized optimization recommendations, and substantive Markdown report rendering.
- **Fixtures & tests:** `tests/fixtures/monthly_closeout/sample_2026_10_routine/`, `tests/fixtures/monthly_closeout/sample_report/`, and `tests/test_monthly_closeout.py` (`71` tests covering all `#2194` scenarios plus explicit no-false-pass and regression probes; zero `SKILL.md` files inside `tests/fixtures/`).

## Playbook decision rationale

- `playbookVersion: 1` was deliberately omitted so `/gaia-monthly-closeout` is an ordinary user-invocable skill, because `CLAUDE.md` § Playbook-First Policy reserves `playbookVersion: 1` for agent-executed `gaia dev` mutation playbooks, whereas `#2194` specifies a user-invocable multi-skill closeout conductor whose fail-closed deterministic invariants are enforced by `scripts/monthly_closeout`.

## Sample report counts & reproduction commands

- **Counts:** `3/3` named skills (`reviewed=3, missing=0`), `3/3` generic nodes (`reviewed=3, missing=0`), `1` suite, `3` contributors, `10` evidence rows, `monthProfile=active-changes`, `cutoffStatus=final`, `verdict=held` (`1` contested challenger without canonical penalty, `1` human-gated hold on `website-production-publish`, preview explicitly disclosed as `fixture-simulated`).
- **Run command:**
  ```bash
  python3 -m scripts.monthly_closeout run \
    --month 2026-10 \
    --repo-root tests/fixtures/monthly_closeout/sample_2026_10_routine \
    --out-dir tests/fixtures/monthly_closeout/sample_report \
    --mode read-only \
    --baseline tests/fixtures/monthly_closeout/sample_2026_10_routine/baseline.json \
    --inputs tests/fixtures/monthly_closeout/sample_2026_10_routine/inputs.json \
    --now 2026-11-01T00:05:00Z \
    --source-sha fixture-sample-2026-10 \
    --fixture
  ```
- **Validate ledger command:**
  ```bash
  python3 -m scripts.monthly_closeout validate-ledger \
    --ledger tests/fixtures/monthly_closeout/sample_report/closeout-ledger.json
  ```

## Verification receipt (on reviewed HEAD `5bac600914eb1efa4be7fa893431f57b0f4acef3`)

| Check | Command | Exit | Result |
| --- | --- | --- | --- |
| Monthly closeout tests | `python3 -m pytest tests/test_monthly_closeout.py -v` | `0` | `71 passed` |
| Ruff lint | `ruff check scripts/monthly_closeout tests/test_monthly_closeout.py` | `0` | `All checks passed!` |
| Quick skill validation | `python3 scripts/quick_validate_skill.py .agents/skills/gaia-monthly-closeout` | `0` | `Skill is valid!` |
| Playbook contract check | `python3 scripts/check_playbook_contract.py` | `0` | `2 playbook(s), 85 canonical skill(s) scanned` |
| Repo-wide skill validation | `python3 scripts/validate_skills.py` | `0` | `Skills scanned: 85, Total Errors: 0, Total Warnings: 64` (pre-existing warnings in unrelated skills) |
| Mirror byte-equality | `cmp -s .agents/skills/gaia-monthly-closeout/SKILL.md .claude/skills/gaia-monthly-closeout/SKILL.md` | `0` | Byte-identical |
| Mirror sync check | `python3 scripts/sync_agent_skill_mirror.py --check` | `1` | Solely due to untouched pre-existing host tool noise `.claude/skills/graft/SKILL.md` (`git diff HEAD -- .agents/skills/graft/SKILL.md` empty) |
| Evidence policy check | `python3 scripts/check_evidence_policy.py --check` | `0` | `0 violations` |
| Sample ledger validation | `python3 -m scripts.monthly_closeout validate-ledger --ledger tests/fixtures/monthly_closeout/sample_report/closeout-ledger.json` | `0` | `VALID` |
| Diff whitespace check | `git diff --check origin/dev/november-2026-cosmetics..5bac60091` | `0` | Clean |
| Independent review (`pi` Terra) | `pi --model openai-codex/gpt-6.1-terra --thinking high --no-session -p ...` | `0` | Verdict: **PASS** on `5bac600914eb1efa4be7fa893431f57b0f4acef3` (explicitly noting as non-blocking scope boundaries that interactive slash-command discovery/invocation and live-browser website preview were not executed in the fixture-only review). |

## Seats used

| Agent / Seat | Provider / Model | Role / Outcome |
| --- | --- | --- |
| `Agy Neon (orchestrator/planner)` | Google / Gemini | Lane planning, audit, git commits/push, verification gates, PR creation |
| `Agy Hydrogen High (worker)` | Google / Gemini 4 Hydrogen (High) | Code/skill/test implementation, fixture regeneration, and handoff authoring |
| `Pi reviewer (Terra)` | `openai-codex/gpt-6.1-terra` (High) | Independent adversarial reviews across iterations through final `PASS` on `5bac600914eb1efa4be7fa893431f57b0f4acef3` |
