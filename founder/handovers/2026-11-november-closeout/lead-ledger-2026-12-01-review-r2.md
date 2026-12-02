# Lead decision ledger — shared-review findings 2026-12-01 ~18:10 PST (all ACCEPTED)
Reviews: /tmp/claude-rev/review-2600-r2.md, review-2601-r2.md, review-2596.md (read them in full).

## #2600 cli/dec01-rename-namespace (worktree ~/nov-wt/claude-rename, head 85881d2f3) — FIRST
R1 critical: hold canonicalTransactionLock across planning, preflights, snapshot, apply and rollback (find the existing lock helper; follow how timeline/calibrate writers take it; avoid self-deadlock with nested writers that also take it — re-entrant or pass-through). Test: a concurrent writer is blocked/refused, never silently overwritten.
R2: GitHub URL protection must cover the complete URL span including ( ) [ ] in paths (e.g. https://github.com/acme/repo/blob/main/docs/(kit)/SKILL.md); named + generic tests.
R3: rollback contract: document that .gaia/canonical-transactions/ operational state is excluded; tests assert everything else byte-identical and that the shared lock file is never removed.

## #2601 cli/dec01-evidence-lineage (+ #2598 schema) (worktree ~/nov-wt/claude-lineage, head b25b33623) — SECOND
L1 critical: a capstone whose own suiteRef equals its id (registry: t3dotgg/tstack) is self-reference, not membership; still reject membership in a different suite. Test with that shape.
L2 critical: component set = union of capstone suiteComponents, manifest membership and records whose suiteRef points at the capstone (registry: addy-osmani/idea-refine → addy-osmani/agent-skills). Preflight: propagate to all; if the three sources disagree, REFUSE with the list of inconsistent records and the command to fix topology — never silently omit. Re-run the undeclared zero-diff proof and the gsd replay; report whether any real suite is refused by the new consistency check.
L3: shadow-mode lineage dedup must keep the higher github-stars row (star-count tie-break after eligibility), matching legacy; saturated-rows regression test.

## #2596 cli/dec01-docs-link (worktree ~/nov-wt/claude-docslink, head 9211de698) — THIRD
D1: --installable false always removes links.github if present (even when installable already false), counted as a change; test.
D2: refuse removing links.github (via --installable false or --github-link '') from a non-suite named skill at 3★+ (Star Bar, META §2.4); point to the rank workflow (dev-calibrate); test refusal leaves the file unchanged. Check no real registry record is affected by the new refusal in an existing flow.
D3: catch urlparse ValueError (e.g. https://[bad) → _fail_dev_preflight; test.
D4: trailing whitespace from CRLF files on added lines — keep the files' existing line endings, no stray whitespace.
