# RUN: native /code-review vs mattpocock/code-review (Standards axis)

- Mode: challenger reconnaissance. Focus this week: native platform capabilities that may beat a named skill.
- Fetched (observed UTC, host code.claude.com): `code-review-local.md` 2026-12-16T03:17:22Z (captured here, sha256 ac9c82c28fbb4168a62b2996bb615ed7de4309ac4d55ccc7e53b6ff1caab4fac); `commands.md` 2026-12-16T03:17:07Z (sha256 a728db09a3fba36b79f85c6d3bbf7b6e52595d525c7b04df444a32cc4aab7ea5, not committed); `changelog.md` 2026-12-16T03:17:07Z (1.6 MB, sha256 a993d9537275921bdd820d99d030d58ef88e633d37c3fb04d32cf55973db59e8, not committed; used for version 2.1.348 and release date 2026-12-15).
- Budget: 1 external host, 4 pages fetched this run across both leads, 2 leads, 1 comparison target per lead.
- Result: lead `claude-code-review-twin-axis-001` validated (`gaia dev frontier lead-validate`), disposition `candidate`, narrowed to the Standards axis; the Spec axis has no documented native counterpart.
- Match: advisory lexical, top hit is the declared target (driven by the lead's own wording). Dedupe: not a duplicate of the 5 leads scanned.
- Not done: no experiment, no upstream SKILL.md fetch, no verification request. Events were logged in one batch after the artifacts existed (the skill asks for logging as it happens; this run logged late).

## Triage (separate session, declared-unauthenticated independence)
- `meta-verification.json`: `deferred_at_triage` (action `hold`). Reason: the named skill's Standards axis rests on its registry description, not upstream bytes, and a planted-violations fixture with standards in CLAUDE.md favours the native command. Reopen only after upstream SKILL.md is pinned and the fixture is axis-neutral.
- Erratum found by the reviewer: the lead's counterevidence that nits are hidden by default is slightly overstated, since nits that are REVIEW.md violations still surface by default. The lead bytes are unchanged because their digest is bound in the triage record.
